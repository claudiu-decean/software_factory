// Package greet builds greetings.
package greet

import (
	"errors"
	"strings"
)

// ErrEmptyName is returned when the name is blank.
var ErrEmptyName = errors.New("name must not be empty")

// Greet returns a greeting for name.
func Greet(name string) (string, error) {
	trimmed := strings.TrimSpace(name)
	if trimmed == "" {
		return "", ErrEmptyName
	}
	return "Hello, " + trimmed + "!", nil
}
