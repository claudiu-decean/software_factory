//! {{name}}: {{description}}

/// Error returned when the name is blank.
#[derive(Debug, PartialEq, Eq)]
pub struct EmptyName;

impl std::fmt::Display for EmptyName {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str("name must not be empty")
    }
}

impl std::error::Error for EmptyName {}

/// Return a greeting for `name`.
///
/// # Errors
/// Returns [`EmptyName`] if `name` is blank.
pub fn greet(name: &str) -> Result<String, EmptyName> {
    let trimmed = name.trim();
    if trimmed.is_empty() {
        return Err(EmptyName);
    }
    Ok(format!("Hello, {trimmed}!"))
}
