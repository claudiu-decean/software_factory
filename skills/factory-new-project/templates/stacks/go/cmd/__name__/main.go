// Command {{name}}: {{description}}
package main

import (
	"fmt"
	"os"

	"github.com/{{owner}}/{{name}}/internal/greet"
)

func main() {
	msg, err := greet.Greet("world")
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	fmt.Println(msg)
}
