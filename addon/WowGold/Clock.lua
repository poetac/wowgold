-- The market clock: is now a buy time, a sell time or neither? (owner, Dec 27, 2026: "wait to buy all of our
-- consumables and gear until the low trend times and sell all of the items we gather at the peak times ... I would
-- like an indicator of [whether] you are currently playing during a buy time or a sell time or a neutral time").
-- The pattern comes in the data file (`clock`, built once a day from the last four weeks of the auction house's hourly
-- prices by the wowgold pipeline, clock.py): per kind of good, 168 scores, one per hour of the week in UTC (Monday
-- 00:00 UTC first), in tenths of a percent against the good's own week. A kind is in the file only when its hours held
-- in the weeks left out to test them; the rest are named in `u` and shown as unknown.
-- Shown in the minimap tooltip, at the top of the auction house panel, and by /gl clock. It reads; it never acts.

local ADDON, ns = ...
local WG = ns.WG
local W = WG.W

local C = {}
WG.Clock = C

local HOUR, WEEK = 3600, 168

-- 0..167: the UTC hour of the week, Monday 00:00 UTC first (date's wday: 1 is Sunday)
function C.Cell(t)
	local u = date("!*t", t)
	return ((u.wday + 5) % 7) * 24 + u.hour
end

function C.Info()
	local ck = WG.Data().clock
	if type(ck) ~= "table" or type(ck.k) ~= "table" then return nil end
	return ck
end

local function score(k, cell)
	local s = k.s
	if type(s) ~= "table" or #s ~= WEEK then return nil end
	return s[cell + 1]
end

-- "low", "high" or "normal" for a kind at a cell
local function band(k, cell, t)
	local v = score(k, cell)
	if not v then return nil, nil end
	if v <= -t then return "low", v end
	if v >= t then return "high", v end
	return "normal", v
end

-- The next hour (epoch at its start) when the kind is `want` ("low" or "high"), within a week.
function C.Next(k, want, now, t)
	local start = now - (now % HOUR)
	for i = 1, WEEK - 1 do
		local at = start + i * HOUR
		if band(k, C.Cell(at), t) == want then return at end
	end
	return nil
end

-- "Sat 1 pm" in the game client's local time (his Mac's clock: Phoenix)
function C.HourText(epoch)
	if not epoch then return "" end
	local h = tonumber(date("%H", epoch)) or 0
	return date("%a ", epoch) .. ((h % 12 == 0) and 12 or (h % 12)) .. (h < 12 and " am" or " pm")
end

-- the panel is parchment (dark ink); tooltips and chat are dark (the game's light colours)
local LIGHT = { [W.GREEN] = W.LIGHT.GREEN, [W.GRAY] = W.LIGHT.GRAY, [W.ORANGE] = "ff9933" }
local function ink(color, light) return light and (LIGHT[color] or color) or color end

local function pct(v) return string.format("%d%%", math.floor(math.abs(v) / 10 + 0.5)) end

-- What now means for each kind: { state = "buy"|"sell"|"both"|"neutral", kinds = { {k, name, side, band, v, line,
-- color} }, unknown = { names } }; nil when the data file has no clock.
function C.Now(now)
	local ck = C.Info()
	if not ck then return nil end
	now = now or time()
	local t = tonumber(ck.t) or 20
	local cell = C.Cell(now)
	local out = { kinds = {}, unknown = ck.u or {} }
	local buy, sell = false, false
	for _, k in ipairs(ck.k) do
		local b, v = band(k, cell, t)
		if b then
			local name = k.n or k.k or "?"
			local r = { k = k.k, name = name, side = k.side, band = b, v = v }
			if k.side == "buy" then
				if b == "low" then
					buy = true
					r.line, r.color = "buy now, about " .. pct(v) .. " under its week", W.GREEN
				else
					local nx = C.Next(k, "low", now, t)
					local when = nx and ("cheaper from " .. C.HourText(nx)) or "no cheaper hour this week"
					if b == "high" then
						r.line, r.color = "wait if you can (" .. pct(v) .. " dear); " .. when, W.ORANGE
					else
						r.line, r.color = "ordinary hour; " .. when, W.GRAY
					end
				end
			else
				if b == "high" then
					sell = true
					r.line, r.color = "sell now, about " .. pct(v) .. " over its week", W.GREEN
				else
					local nx = C.Next(k, "high", now, t)
					local when = nx and ("better from " .. C.HourText(nx)) or "no better hour this week"
					if b == "low" then
						r.line, r.color = "hold if you can (" .. pct(v) .. " cheap); " .. when, W.ORANGE
					else
						r.line, r.color = "ordinary hour; " .. when, W.GRAY
					end
				end
			end
			table.insert(out.kinds, r)
		end
	end
	out.state = (buy and sell) and "both" or (buy and "buy") or (sell and "sell") or "neutral"
	return out
end

-- The one-line answer: "Buy time: consumables" / "Sell time: cloth and mooncloth" / "Buy and sell time" / "Neutral time"
function C.Headline(now, light)
	local n = C.Now(now)
	if not n then return nil end
	local function names(side, b)
		local t = {}
		for _, r in ipairs(n.kinds) do
			if r.side == side and r.band == b then table.insert(t, r.name:lower()) end
		end
		return table.concat(t, ", ")
	end
	if n.state == "both" then
		return W.Color(ink(W.GREEN, light), "Buy and sell time") .. ": buy " .. names("buy", "low") .. "; sell " .. names("sell", "high"), n
	elseif n.state == "buy" then
		return W.Color(ink(W.GREEN, light), "Buy time") .. ": " .. names("buy", "low"), n
	elseif n.state == "sell" then
		return W.Color(ink(W.GREEN, light), "Sell time") .. ": " .. names("sell", "high"), n
	end
	return W.Color(ink(W.GRAY, light), "Neutral time"), n
end

-- One line per kind, then the unknown ones: { text } for chat and tooltips
function C.Lines(now, light)
	local n = C.Now(now)
	if not n then return { "Market clock: no pattern in the data file yet (the sync brings it)." } end
	local lines = {}
	for _, r in ipairs(n.kinds) do
		table.insert(lines, r.name .. ": " .. W.Color(ink(r.color, light), r.line))
	end
	if #n.unknown > 0 then
		table.insert(lines, W.Color(ink(W.GRAY, light), "Unknown (the pattern did not hold): " .. table.concat(n.unknown, ", ")))
	end
	return lines
end

function C.ChatLines(now)
	local head = C.Headline(now, true)
	local out = { "Market clock: " .. (head or "no pattern yet") }
	if head then
		for _, l in ipairs(C.Lines(now, true)) do table.insert(out, "  " .. l) end
		table.insert(out, "  From the last four weeks of the auction house, by hour and weekday. A tie-breaker: a "
			.. "listing under its usual price is worth buying at any hour.")
	end
	return out
end

-- The tooltip block (minimap coin, addon compartment)
function C.Tooltip(tip)
	if not tip then return end
	local head = C.Headline(nil, true)
	if not head then return end
	tip:AddDoubleLine("Market clock", head, 1, 0.82, 0, 1, 1, 1)
	for _, l in ipairs(C.Lines(nil, true)) do tip:AddLine("  " .. l, 0.8, 0.8, 0.8, true) end
end

-- A note row at the top of the auction house panel's Buy & sell tab
function C.Rows(rows)
	local head = C.Headline()
	if not head then return 0 end
	local detail = C.Lines()
	table.insert(detail, "From the last four weeks of the auction house, by hour and weekday. A tie-breaker: a listing "
		.. "under its usual price is worth buying at any hour.")
	table.insert(rows, { kind = "note", text = head, detail = detail })
	return 1
end
