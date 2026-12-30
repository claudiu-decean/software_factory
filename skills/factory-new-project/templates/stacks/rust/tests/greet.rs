use {{package}}::{EmptyName, greet};

#[test]
fn returns_greeting() {
    assert_eq!(greet("Ada"), Ok("Hello, Ada!".to_string()));
}

#[test]
fn rejects_blank_name() {
    assert_eq!(greet("  "), Err(EmptyName));
}
