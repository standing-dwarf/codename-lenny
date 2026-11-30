package cmd

import (
	"fmt"

	"github.com/spf13/cobra"
)

var runCmd = &cobra.Command{
	Use:   "run <slug>",
	Short: "Run a course, given its slug",
	Args: func(cmd *cobra.Command, args []string) error {
		if err := cobra.ExactArgs(1)(cmd, args); err != nil {
			return err
		}
		if args[0] == "" {
			return fmt.Errorf("slug must not be empty")
		}
		return nil
	},
	Run: func(cmd *cobra.Command, args []string) {
	},
}
