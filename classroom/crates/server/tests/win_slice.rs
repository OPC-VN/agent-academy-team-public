#![cfg(windows)]

use academy_classroom::slice::router;
use std::{error::Error, path::PathBuf};
use tokio::{
    io::{AsyncReadExt, AsyncWriteExt},
    net::{TcpListener, TcpStream},
};

const ROUTE: &str = "/api/classroom/_slice/run";

async fn start(marker: Option<PathBuf>) -> Result<std::net::SocketAddr, Box<dyn Error>> {
    let listener = TcpListener::bind("127.0.0.1:0").await?;
    let address = listener.local_addr()?;
    let app = router(
        PathBuf::from(env!("CARGO_BIN_EXE_academy-classroom")),
        marker,
    );
    tokio::spawn(async move {
        let _ = axum::serve(listener, app).await;
    });
    Ok(address)
}

async fn send(
    stream: &mut TcpStream,
    address: std::net::SocketAddr,
    body: &str,
) -> std::io::Result<()> {
    let request = format!("POST {ROUTE} HTTP/1.1\r\nHost: {address}\r\nConnection: close\r\nContent-Type: application/json\r\nContent-Length: {}\r\n\r\n{body}", body.len());
    stream.write_all(request.as_bytes()).await
}

async fn exchange(address: std::net::SocketAddr, body: &str) -> Result<String, Box<dyn Error>> {
    let mut client = TcpStream::connect(address).await?;
    send(&mut client, address, body).await?;
    let mut response = String::new();
    client.read_to_string(&mut response).await?;
    Ok(response)
}

#[cfg(not(debug_assertions))]
#[tokio::test]
async fn release_route_is_absent() -> Result<(), Box<dyn Error>> {
    let response = exchange(start(None).await?, "{}").await?;
    assert!(response.starts_with("HTTP/1.1 404"), "{response}");
    Ok(())
}

#[cfg(debug_assertions)]
mod debug {
    use super::*;
    use academy_classroom::slice::ProcessWitness;
    use serde_json::Value;
    use std::{io, time::Duration};
    use tokio::time::{sleep, timeout};

    static PROCESS_TEST: tokio::sync::Mutex<()> = tokio::sync::Mutex::const_new(());

    fn marker(name: &str) -> PathBuf {
        std::env::temp_dir().join(format!(
            "academy-win-slice-{}-{name}.pids",
            std::process::id()
        ))
    }

    struct Marker(PathBuf);
    impl Drop for Marker {
        fn drop(&mut self) {
            let _ = std::fs::remove_file(&self.0);
        }
    }

    async fn process_ids(path: &PathBuf) -> io::Result<Vec<u32>> {
        loop {
            match std::fs::read_to_string(path) {
                Ok(text) => {
                    let ids: Vec<_> = text
                        .split_whitespace()
                        .map(str::parse::<u32>)
                        .collect::<Result<_, _>>()
                        .map_err(io::Error::other)?;
                    if ids.len() == 2 {
                        return Ok(ids);
                    }
                }
                Err(error) if error.kind() == io::ErrorKind::NotFound => {}
                Err(error) => return Err(error),
            }
            sleep(Duration::from_millis(25)).await;
        }
    }

    async fn witnesses(path: &PathBuf) -> io::Result<Vec<ProcessWitness>> {
        let ids = process_ids(path).await?;
        let witnesses = ids
            .into_iter()
            .map(ProcessWitness::open)
            .collect::<io::Result<Vec<_>>>()?;
        for witness in &witnesses {
            assert!(
                !witness.exited()?,
                "process already exited before the control check"
            );
        }
        Ok(witnesses)
    }

    async fn all_exited(witnesses: &[ProcessWitness]) -> io::Result<()> {
        loop {
            let mut running = false;
            for witness in witnesses {
                running |= !witness.exited()?;
            }
            if !running {
                return Ok(());
            }
            sleep(Duration::from_millis(20)).await;
        }
    }

    fn decode(response: &str) -> Result<Value, Box<dyn Error>> {
        assert!(response.starts_with("HTTP/1.1 200"), "{response}");
        let (_, body) = response.split_once("\r\n\r\n").ok_or("missing body")?;
        Ok(serde_json::from_str(body)?)
    }

    #[tokio::test]
    async fn stdin_closed_after_write() -> Result<(), Box<dyn Error>> {
        let _serial = PROCESS_TEST.lock().await;
        let value =
            decode(&exchange(start(None).await?, r#"{"stdin":"hello","timeout_ms":4000}"#).await?)?;
        assert_eq!(value["lines"][0], "hello");
        assert_eq!(value["exit"], 0);
        Ok(())
    }

    #[tokio::test]
    async fn utf8_lines_preserved() -> Result<(), Box<dyn Error>> {
        let _serial = PROCESS_TEST.lock().await;
        let value = decode(
            &exchange(
                start(None).await?,
                r#"{"stdin":"Tiếng Việt\nDòng hai","timeout_ms":4000}"#,
            )
            .await?,
        )?;
        assert_eq!(
            value["lines"],
            serde_json::json!(["Tiếng Việt", "Dòng hai"])
        );
        Ok(())
    }

    #[tokio::test]
    async fn timeout_kills_process_tree() -> Result<(), Box<dyn Error>> {
        let _serial = PROCESS_TEST.lock().await;
        let marker = Marker(marker("timeout"));
        let addr = start(Some(marker.0.clone())).await?;
        let (response, handles) = tokio::join!(
            exchange(addr, r#"{"stdin":"","timeout_ms":1000,"sleep":true}"#),
            timeout(Duration::from_secs(1), witnesses(&marker.0)),
        );
        assert_eq!(decode(&response?)?["timed_out"], true);
        timeout(Duration::from_secs(2), all_exited(&handles??))
            .await
            .map_err(|_| "tree survived timeout")??;
        Ok(())
    }

    #[tokio::test]
    async fn cancel_on_client_disconnect() -> Result<(), Box<dyn Error>> {
        let _serial = PROCESS_TEST.lock().await;
        let marker = Marker(marker("cancel"));
        let addr = start(Some(marker.0.clone())).await?;
        let mut client = TcpStream::connect(addr).await?;
        send(
            &mut client,
            addr,
            r#"{"stdin":"","timeout_ms":12000,"sleep":true}"#,
        )
        .await?;
        let handles = timeout(Duration::from_secs(4), witnesses(&marker.0)).await??;
        drop(client);
        timeout(Duration::from_secs(2), all_exited(&handles))
            .await
            .map_err(|_| "tree survived disconnect")??;
        Ok(())
    }
}
