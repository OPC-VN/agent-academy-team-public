use serde_json::Value;
use std::sync::OnceLock;

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum SchemaKind {
    Document,
    Outline,
    Script,
    Quiz,
    EngineRequest,
    EngineResult,
    Settings,
    Event,
    Roles,
}

impl SchemaKind {
    pub const ALL: [Self; 9] = [
        Self::Document,
        Self::Outline,
        Self::Script,
        Self::Quiz,
        Self::EngineRequest,
        Self::EngineResult,
        Self::Settings,
        Self::Event,
        Self::Roles,
    ];

    pub fn name(self) -> &'static str {
        match self {
            Self::Document => "document",
            Self::Outline => "outline",
            Self::Script => "script",
            Self::Quiz => "quiz",
            Self::EngineRequest => "engine-request",
            Self::EngineResult => "engine-result",
            Self::Settings => "settings",
            Self::Event => "event",
            Self::Roles => "roles",
        }
    }

    pub fn from_name(name: &str) -> Option<Self> {
        Self::ALL.into_iter().find(|kind| kind.name() == name)
    }

    fn source(self) -> &'static str {
        match self {
            Self::Document => include_str!("../../../schemas/document.schema.json"),
            Self::Outline => include_str!("../../../schemas/outline.schema.json"),
            Self::Script => include_str!("../../../schemas/script.schema.json"),
            Self::Quiz => include_str!("../../../schemas/quiz.schema.json"),
            Self::EngineRequest => include_str!("../../../schemas/engine-request.schema.json"),
            Self::EngineResult => include_str!("../../../schemas/engine-result.schema.json"),
            Self::Settings => include_str!("../../../schemas/settings.schema.json"),
            Self::Event => include_str!("../../../schemas/event.schema.json"),
            Self::Roles => include_str!("../../../schemas/roles.schema.json"),
        }
    }
}

#[derive(Debug, thiserror::Error)]
#[error("{kind:?} at {first_error_path}: {message}")]
pub struct SchemaError {
    pub kind: SchemaKind,
    pub first_error_path: String,
    pub message: String,
}

static VALIDATORS: [OnceLock<Result<jsonschema::Validator, String>>; SchemaKind::ALL.len()] =
    [const { OnceLock::new() }; SchemaKind::ALL.len()];

pub fn validate(kind: SchemaKind, value: &Value) -> Result<(), SchemaError> {
    let validator = VALIDATORS[kind as usize]
        .get_or_init(|| {
            let schema = serde_json::from_str(kind.source()).map_err(|error| error.to_string())?;
            jsonschema::draft202012::new(&schema).map_err(|error| error.to_string())
        })
        .as_ref()
        .map_err(|message| SchemaError {
            kind,
            first_error_path: String::new(),
            message: message.clone(),
        })?;

    validator.validate(value).map_err(|error| SchemaError {
        kind,
        first_error_path: error.instance_path().to_string(),
        message: error.masked().to_string(),
    })
}
