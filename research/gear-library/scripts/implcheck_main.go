package main

import (
	"encoding/json"
	"fmt"
	"os"

	"github.com/wowsims/forever/sim"
	"github.com/wowsims/forever/sim/core"
)

func main() {
	sim.RegisterAll()
	var ids []int32
	json.NewDecoder(os.Stdin).Decode(&ids)
	out := []int32{}
	for _, id := range ids {
		if core.HasItemEffect(id) {
			out = append(out, id)
		}
	}
	b, _ := json.Marshal(out)
	fmt.Println(string(b))
}
