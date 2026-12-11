use serde::{Deserialize, Serialize};
use std::path::Path;

#[derive(Debug, Clone, Copy)]
pub struct DocLimits {
    pub max_bytes: usize,
    pub max_chars: usize,
    pub max_chunk_chars: usize,
}

impl Default for DocLimits {
    fn default() -> Self {
        Self {
            max_bytes: 2_097_152,
            max_chars: 80_000,
            max_chunk_chars: 2_000,
        }
    }
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Document {
    pub chunks: Vec<Chunk>,
    pub chars: usize,
}

#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct Chunk {
    pub id: String,
    pub heading: Option<String>,
    pub text: String,
    pub page: Option<u32>,
}

#[derive(Debug, thiserror::Error, PartialEq, Eq)]
pub enum DocError {
    #[error("document exceeded the size limit ({bytes} bytes, {chars} characters measured)")]
    TooLarge { bytes: usize, chars: usize },
    #[error("document must be UTF-8")]
    NotUtf8,
    #[error("document is empty")]
    Empty,
    #[error("document type is unsupported: {0}")]
    UnsupportedType(String),
    #[error("document limits must be within classroom/1 bounds")]
    InvalidLimits,
}

impl DocError {
    pub fn code(&self) -> &'static str {
        match self {
            Self::TooLarge { .. } => "document_too_large",
            Self::NotUtf8 => "document_not_utf8",
            Self::Empty => "document_empty",
            Self::UnsupportedType(_) => "converter_missing",
            Self::InvalidLimits => "invalid_document_limits",
        }
    }
}

pub fn ingest_text(filename: &str, bytes: &[u8], limits: &DocLimits) -> Result<Document, DocError> {
    let ceiling = DocLimits::default();
    if !(1..=ceiling.max_bytes).contains(&limits.max_bytes)
        || !(1..=ceiling.max_chars).contains(&limits.max_chars)
        || !(1..=ceiling.max_chunk_chars).contains(&limits.max_chunk_chars)
    {
        return Err(DocError::InvalidLimits);
    }
    let extension = Path::new(filename)
        .extension()
        .and_then(|value| value.to_str())
        .unwrap_or_default();
    let markdown = extension.eq_ignore_ascii_case("md");
    if !markdown && !extension.eq_ignore_ascii_case("txt") {
        return Err(DocError::UnsupportedType(extension.to_owned()));
    }
    if bytes.len() > limits.max_bytes {
        // Rejected before decoding. The character count is not measured in this case.
        return Err(DocError::TooLarge {
            bytes: bytes.len(),
            chars: 0,
        });
    }
    let input = std::str::from_utf8(bytes).map_err(|_| DocError::NotUtf8)?;
    let raw_chars = input.chars().count();
    if raw_chars > limits.max_chars {
        return Err(DocError::TooLarge {
            bytes: bytes.len(),
            chars: raw_chars,
        });
    }
    let input = input.strip_prefix('\u{feff}').unwrap_or(input);
    let clean = input.replace("\r\n", "\n").replace('\r', "\n");
    if clean.trim().is_empty() {
        return Err(DocError::Empty);
    }
    let mut chunks = Vec::new();
    if markdown {
        markdown_sections(&clean, |section, heading| {
            append_chunks(section, heading, limits.max_chunk_chars, &mut chunks)
        });
    } else {
        append_chunks(&clean, None, limits.max_chunk_chars, &mut chunks);
    }
    Ok(Document {
        chunks,
        chars: clean.chars().count(),
    })
}

fn append_chunks(mut text: &str, heading: Option<&str>, limit: usize, chunks: &mut Vec<Chunk>) {
    let mut heading = heading.map(str::to_owned);
    while !text.is_empty() {
        let split = text
            .char_indices()
            .nth(limit)
            .map_or(text.len(), |(offset, next)| {
                let within_limit = &text[..offset];
                within_limit
                    .rfind("\n\n")
                    .map(|offset| offset + 2)
                    .or_else(|| (next == '\n').then_some(offset))
                    .or_else(|| within_limit.rfind('\n').map(|offset| offset + 1))
                    .or_else(|| next.is_whitespace().then_some(offset))
                    .or_else(|| {
                        within_limit.rfind(char::is_whitespace).map(|offset| {
                            offset
                                + within_limit[offset..]
                                    .chars()
                                    .next()
                                    .map_or(1, char::len_utf8)
                        })
                    })
                    .unwrap_or(offset)
            });
        let (piece, remaining) = text.split_at(split);
        let piece = piece.trim_matches('\n');
        if !piece.trim().is_empty() {
            chunks.push(Chunk {
                id: format!("D{}", chunks.len() + 1),
                heading: heading.take(),
                text: piece.to_owned(),
                page: None,
            });
        }
        text = remaining;
    }
}

fn markdown_sections<'a>(input: &'a str, mut emit: impl FnMut(&'a str, Option<&'a str>)) {
    let mut heading = None;
    let mut start = 0;
    let mut position = 0;
    let mut fence: Option<(u8, usize)> = None;
    for line in input.split_inclusive('\n') {
        let visible_line = line.trim_end_matches('\n').trim_start_matches(' ');
        let indent = line.trim_end_matches('\n').len() - visible_line.len();
        if indent <= 3 {
            let bytes = visible_line.as_bytes();
            if let Some(&marker @ (b'`' | b'~')) = bytes.first() {
                let length = bytes.iter().take_while(|&&b| b == marker).count();
                if length >= 3 {
                    match fence {
                        None => fence = Some((marker, length)),
                        Some((active, minimum))
                            if active == marker
                                && length >= minimum
                                && visible_line[length..].trim().is_empty() =>
                        {
                            fence = None;
                        }
                        _ => {}
                    }
                }
            } else if fence.is_none() {
                let count = bytes.iter().take_while(|&&b| b == b'#').count();
                if (1..=6).contains(&count) && bytes.get(count).is_some_and(u8::is_ascii_whitespace)
                {
                    let title = visible_line[count..].trim();
                    let no_suffix = title.trim_end_matches('#');
                    let title = if no_suffix.ends_with(char::is_whitespace) {
                        no_suffix.trim_end()
                    } else {
                        title
                    };
                    if !title.is_empty() {
                        emit(&input[start..position], heading);
                        start = position;
                        heading = Some(title);
                    }
                }
            }
        }
        position += line.len();
    }
    emit(&input[start..], heading);
}
