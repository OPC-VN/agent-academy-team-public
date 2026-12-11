use crate::http::ApiError;
use axum::{
    extract::{Request, State},
    http::{header, HeaderMap, HeaderName, HeaderValue, Method, StatusCode},
    middleware::Next,
    response::{IntoResponse, Response},
};
use base64::{engine::general_purpose::URL_SAFE_NO_PAD, Engine};
use rand::{rngs::OsRng, TryRngCore};
use sha2::{Digest, Sha256};
use std::{
    sync::{Arc, Mutex},
    time::{Duration, Instant},
};
use subtle::ConstantTimeEq;

const ACCOUNT_HEADER: HeaderName = HeaderName::from_static("x-classroom-account");
const TOKEN_HEADER: HeaderName = HeaderName::from_static("x-academy-token");
const COOKIE: &str = "cls_session";
const CODE_TTL: Duration = Duration::from_secs(120);

type CredentialDigest = [u8; 32];

#[derive(Clone)]
pub(crate) struct Account(Option<String>);

impl Account {
    pub(crate) fn require(&self) -> Result<&str, ApiError> {
        self.0.as_deref().ok_or(ApiError::new(
            StatusCode::BAD_REQUEST,
            "account_required",
            "A classroom account is required.",
        ))
    }
}

pub(crate) enum Gate {
    Standalone(Box<Standalone>),
    Embedded(CredentialDigest),
}

pub(crate) struct Standalone {
    hosts: [String; 2],
    handshake: Mutex<Option<Handshake>>,
    cookie_digest: CredentialDigest,
}

struct Handshake {
    code_digest: CredentialDigest,
    expires_at: Instant,
    cookie: String,
}

impl Gate {
    pub(crate) fn standalone(port: u16) -> std::io::Result<(Arc<Self>, String)> {
        let code = random_value()?;
        let cookie = random_value()?;
        let cookie_digest = digest(&cookie);
        let state = Standalone {
            hosts: [format!("127.0.0.1:{port}"), format!("localhost:{port}")],
            handshake: Mutex::new(Some(Handshake {
                code_digest: digest(&code),
                expires_at: Instant::now() + CODE_TTL,
                cookie,
            })),
            cookie_digest,
        };
        Ok((Arc::new(Self::Standalone(Box::new(state))), code))
    }

    pub(crate) fn embedded(token: &str) -> Option<Arc<Self>> {
        (token.chars().count() >= 32
            && token.trim() == token
            && HeaderValue::from_str(token).is_ok_and(|value| value.to_str().is_ok()))
        .then(|| Arc::new(Self::Embedded(digest(token))))
    }

    pub(crate) fn is_embedded(&self) -> bool {
        matches!(self, Self::Embedded(_))
    }
}

pub(crate) async fn enforce(
    State(gate): State<Arc<Gate>>,
    mut request: Request,
    next: Next,
) -> Response {
    let account = match gate.as_ref() {
        Gate::Embedded(expected) => {
            if !single_header(request.headers(), &TOKEN_HEADER)
                .is_some_and(|value| matches_digest(expected, value))
            {
                return ApiError::new(
                    StatusCode::UNAUTHORIZED,
                    "unauthorized",
                    "Authentication is required.",
                )
                .into_response();
            }
            Account(
                single_header(request.headers(), &ACCOUNT_HEADER)
                    .filter(|value| {
                        value.len() <= 512 && !value.is_empty() && value.trim() == *value
                    })
                    .map(str::to_owned),
            )
        }
        Gate::Standalone(auth) => {
            let Some(host) = auth.accepted_host(request.headers()) else {
                return forbidden().into_response();
            };
            let method = request.method();
            if !matches!(*method, Method::GET | Method::HEAD)
                && !auth.same_origin(request.headers(), host)
            {
                return forbidden().into_response();
            }
            if *method == Method::GET && request.uri().path() == "/" {
                if let Some(query) = request.uri().query() {
                    let result = query
                        .strip_prefix("t=")
                        .ok_or_else(forbidden)
                        .and_then(|code| auth.exchange(code, Instant::now()));
                    return result.map_or_else(IntoResponse::into_response, redirect);
                }
            }
            if !auth.has_session(request.headers()) {
                return forbidden().into_response();
            }
            Account(Some("standalone".into()))
        }
    };
    request.extensions_mut().insert(account);
    next.run(request).await
}

impl Standalone {
    fn accepted_host<'a>(&self, headers: &'a HeaderMap) -> Option<&'a str> {
        single_header(headers, &header::HOST).filter(|value| {
            self.hosts
                .iter()
                .any(|host| value.eq_ignore_ascii_case(host))
        })
    }

    fn same_origin(&self, headers: &HeaderMap, host: &str) -> bool {
        single_header(headers, &header::ORIGIN)
            .and_then(|value| value.strip_prefix("http://"))
            .is_some_and(|origin_host| origin_host.eq_ignore_ascii_case(host))
    }

    fn has_session(&self, headers: &HeaderMap) -> bool {
        let mut matches = headers
            .get_all(header::COOKIE)
            .iter()
            .filter_map(|value| value.to_str().ok())
            .flat_map(|value| value.split(';'))
            .filter_map(|pair| pair.trim().split_once('='))
            .filter_map(|(key, value)| (key == COOKIE).then_some(value));
        matches
            .next()
            .is_some_and(|value| matches_digest(&self.cookie_digest, value))
            && matches.next().is_none()
    }

    fn exchange(&self, code: &str, now: Instant) -> Result<String, ApiError> {
        let mut handshake = self.handshake.lock().map_err(|_| ApiError::unavailable())?;
        let available = handshake.as_ref().ok_or_else(forbidden)?;
        if now >= available.expires_at {
            *handshake = None;
            return Err(forbidden());
        }
        if !matches_digest(&available.code_digest, code) {
            return Err(forbidden());
        }
        handshake
            .take()
            .map(|available| available.cookie)
            .ok_or_else(forbidden)
    }
}

fn single_header<'a>(headers: &'a HeaderMap, key: &HeaderName) -> Option<&'a str> {
    let values = headers.get_all(key);
    let mut iter = values.iter();
    let value = iter.next()?.to_str().ok()?;
    iter.next().is_none().then_some(value)
}

fn redirect(cookie: String) -> Response {
    (
        StatusCode::SEE_OTHER,
        [
            (header::LOCATION, "/".to_owned()),
            (
                header::SET_COOKIE,
                format!("{COOKIE}={cookie}; HttpOnly; SameSite=Strict; Path=/"),
            ),
        ],
    )
        .into_response()
}

fn forbidden() -> ApiError {
    ApiError::new(StatusCode::FORBIDDEN, "forbidden", "Access is forbidden.")
}

fn random_value() -> std::io::Result<String> {
    let mut random = [0_u8; 32];
    OsRng
        .try_fill_bytes(&mut random)
        .map_err(std::io::Error::other)?;
    Ok(URL_SAFE_NO_PAD.encode(random))
}

fn digest(value: &str) -> CredentialDigest {
    Sha256::digest(value.as_bytes()).into()
}

fn matches_digest(expected: &CredentialDigest, value: &str) -> bool {
    bool::from(expected.ct_eq(&digest(value)))
}

#[cfg(test)]
#[allow(clippy::expect_used, clippy::unwrap_used)]
mod tests {
    use super::*;

    #[test]
    fn one_time_token_expires() {
        let (gate, code) = Gate::standalone(20_000).expect("randomness");
        let Gate::Standalone(auth) = gate.as_ref() else {
            panic!("expected standalone");
        };
        let expires_at = auth.handshake.lock().unwrap().as_ref().unwrap().expires_at;
        assert!(auth.exchange(&code, expires_at).is_err());
        assert!(auth.handshake.lock().unwrap().is_none());
    }

    #[test]
    fn bad_code_does_not_consume_the_valid_code() {
        let (gate, code) = Gate::standalone(20_000).expect("randomness");
        let Gate::Standalone(auth) = gate.as_ref() else {
            panic!("expected standalone");
        };
        assert!(auth.exchange("incorrect", Instant::now()).is_err());
        assert!(auth.exchange(&code, Instant::now()).is_ok());
        assert!(auth.exchange(&code, Instant::now()).is_err());
    }
}
