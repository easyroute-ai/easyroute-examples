package easyroute

import (
	"encoding/json"
	"fmt"
)

// FormatCost renders a cost in US dollars for people.
func FormatCost(usd *float64) string {
	if usd == nil {
		return "cost not reported"
	}

	return fmt.Sprintf("$%.6f", *usd)
}

// parseCost reads "cost", the field that EasyRoute adds to the standard "usage" object.
func parseCost(usageJSON string) *float64 {
	var usage struct {
		Cost *float64 `json:"cost"`
	}
	if json.Unmarshal([]byte(usageJSON), &usage) != nil {
		return nil
	}

	return usage.Cost
}
