// levelsim: stdin JSON lines {"id":..,"sim":RaidSimRequest} or {"id":..,"weights":StatWeightsRequest} -> protojson results.
package main

import (
	"bufio"
	"encoding/json"
	"fmt"
	"os"

	"github.com/wowsims/forever/sim"
	"github.com/wowsims/forever/sim/core"
	"github.com/wowsims/forever/sim/core/proto"
	"google.golang.org/protobuf/encoding/protojson"
)

func main() {
	sim.RegisterAll()
	sc := bufio.NewScanner(os.Stdin)
	sc.Buffer(make([]byte, 64<<20), 64<<20)
	um := protojson.UnmarshalOptions{DiscardUnknown: true}
	mo := protojson.MarshalOptions{UseEnumNumbers: false}
	for sc.Scan() {
		var m map[string]json.RawMessage
		if err := json.Unmarshal(sc.Bytes(), &m); err != nil {
			fmt.Printf("{\"error\":%q}\n", err.Error())
			continue
		}
		var id string
		json.Unmarshal(m["id"], &id)
		var out []byte
		if raw, ok := m["sim"]; ok {
			req := &proto.RaidSimRequest{}
			if err := um.Unmarshal(raw, req); err != nil {
				fmt.Printf("{\"id\":%q,\"error\":%q}\n", id, err.Error())
				continue
			}
			res := core.RunRaidSim(req)
			if res.Error != nil {
				eb, _ := json.Marshal(map[string]any{"id": id, "error": res.Error.Message})
				os.Stdout.Write(append(eb, '\n'))
				continue
			}
			p := res.RaidMetrics.Parties[0].Players[0]
			flat := map[string]any{"dps": p.Dps.Avg, "hps": p.Hps.Avg, "tps": p.Threat.Avg, "dtps": p.Dtps.Avg}
			b, _ := json.Marshal(flat)
			out = b
		} else if raw, ok := m["weights"]; ok {
			req := &proto.StatWeightsRequest{}
			if err := um.Unmarshal(raw, req); err != nil {
				fmt.Printf("{\"id\":%q,\"error\":%q}\n", id, err.Error())
				continue
			}
			res := core.StatWeights(req)
			b, _ := mo.Marshal(res)
			out = b
		}
		var o map[string]json.RawMessage
		json.Unmarshal(out, &o)
		if o == nil {
			o = map[string]json.RawMessage{}
		}
		idb, _ := json.Marshal(id)
		o["id"] = idb
		b, _ := json.Marshal(o)
		os.Stdout.Write(append(b, '\n'))
	}
}
