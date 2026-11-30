package cmd

import (
	"github.com/spf13/cobra"
)

var initCmd = &cobra.Command{
	Use: "init",
	Short: "Initialize lenny in this path",
	Run: func(cmd *cobra.Command, args []string) {
	},
}