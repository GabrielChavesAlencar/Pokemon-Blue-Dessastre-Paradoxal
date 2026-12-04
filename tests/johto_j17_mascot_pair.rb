# Entirely inert contract test. Numbers below are arbitrary fixture IDs, not reservations.
require ARGV.fetch(0)
M = BlueJohtoMascotPair

def check(value, message)
  raise message unless value
end

fixture_anchor = [1999, 2, 3, 8].freeze
rooms = {
  "HOOH" => {"role"=>"BELL_TOWER_ROOF", "target"=>[1998, 4, 5, 2],
             "return_to"=>fixture_anchor, "native_review_sha256"=>"1" * 64},
  "LUGIA" => {"role"=>"WHIRL_ISLANDS_CHAMBER", "target"=>[1997, 8, 3, 4],
              "return_to"=>fixture_anchor, "native_review_sha256"=>"2" * 64}
}
review = {"schema"=>"johto-mascot-pair-v1", "region"=>"JOHTO",
          "mode"=>"EXPLICIT_CHOICE_NO_MIGRATION_DEFAULT", "shared_return"=>fixture_anchor, "rooms"=>rooms}
story = "a" * 64
ritual = {"region"=>"JOHTO", "kind"=>"J17_KIMONO_AND_RITUAL", "guardian"=>"HOOH", "adventure_key"=>story, "committed"=>true}
league = {"region"=>"JOHTO", "kind"=>"J20_DURABLE_JOHTO_LEAGUE", "adventure_key"=>story, "committed"=>true}
bytes = JSON.generate(review)
base = {reviewed_bytes: bytes, approved_sha256: Digest::SHA256.hexdigest(bytes), adventure_key: story,
        region: "JOHTO", selection: "HOOH", species: "HOOH", arrival: fixture_anchor,
        kimono_ritual: ritual, bag_keys: %w[RAINBOWWING CLEARBELL SILVERWING TIDALBELL]}
before = Marshal.dump(base)
call = ->(**extra) { M.plan(**base.merge(extra)) }
check(call.call[:status] == :eligible, "HG primary")
check(call.call[:role] == "BELL_TOWER_ROOF", "HG room")
check(call.call(species: "LUGIA") == :johto_league_not_certified, "HG secondary before league")
check(call.call(species: "LUGIA", local_league: league)[:role] == "WHIRL_ISLANDS_CHAMBER", "HG secondary after league")
check(call.call(selection: "LUGIA", species: "LUGIA",
                kimono_ritual: ritual.merge("guardian"=>"LUGIA"))[:role] == "WHIRL_ISLANDS_CHAMBER", "SS primary")
check(call.call(selection: "LUGIA") == :johto_league_not_certified, "SS secondary before league")
check(call.call(selection: "LUGIA", local_league: league)[:role] == "BELL_TOWER_ROOF", "SS secondary after league")
check(call.call[:return_to] == call.call(species: "LUGIA", local_league: league)[:return_to], "returns drift")
check(call.call[:target] != call.call(species: "LUGIA", local_league: league)[:target], "rooms merged")
check(call.call(selection: nil) == :selection_undefined, "default on old save")
check(call.call(selection: "CRYSTAL") == :selection_undefined, "crystal misinterpreted")
check(call.call(species: "SUICUNE") == :unsupported_species, "out of scope")
check(call.call(region: "KANTO") == :wrong_adventure, "outside Johto")
check(call.call(arrival: [1999, 2, 3, 2]) == :wrong_return, "wrong facing")
check(call.call(arrival: [1999.0, 2, 3, 8]) == :wrong_return, "float accepted")
check(call.call(selection: "LUGIA", species: "LUGIA") == :campaign_not_certified,
      "different guardian ritual reused in same adventure")
check(call.call(kimono_ritual: nil) == :campaign_not_certified, "no ritual")
check(call.call(kimono_ritual: ritual.merge("committed"=>1)) == :campaign_not_certified, "wrong ritual boolean")
check(call.call(kimono_ritual: ritual.merge("kind"=>"KIMONO_FIVE_WINS")) == :campaign_not_certified, "five wins substituted cert")
check(call.call(species: "LUGIA", local_league: league.merge("kind"=>"LANCE_DEFEATED")) == :johto_league_not_certified,
      "Lance substituted")
check(call.call(species: "LUGIA", local_league: league.merge("region"=>"KALOS")) == :johto_league_not_certified, "wrong league")
check(call.call(species: "LUGIA", local_league: league.merge("adventure_key"=>"b" * 64)) == :johto_league_not_certified,
      "foreign adventure")
check(call.call(bag_keys: %w[SILVERWING TIDALBELL]) == :required_keys_missing, "wings or bells swapped")
check(call.call(species: "LUGIA", local_league: league, bag_keys: %w[TIDALBELL]) == :required_keys_missing, "missing secondary wing")
check(call.call(outcomes: {"HOOH"=>"caught"}) == :already_resolved, "duplicate catch")
check(call.call(outcomes: {"HOOH"=>"defeated"}) == :already_resolved, "defeat repeats by itself")
check(call.call(outcomes: {"HOOH"=>"bogus"}) == :invalid_progress, "unknown state")
check(call.call(active_battle: "LUGIA") == :busy, "concurrent battle")
check(call.call(approved_sha256: nil) == :sealed_no_native_review, "no reviewed bytes allowed")
check(call.call(reviewed_bytes: bytes + " ") == :sealed_no_native_review, "wrong digest allowed")
invalid = bytes.sub('"region":"JOHTO"', '"region":"KANTO","region":"JOHTO"')
check(call.call(reviewed_bytes: invalid, approved_sha256: Digest::SHA256.hexdigest(invalid)) == :sealed_no_native_review,
      "duplicate JSON key")
mutations = [
  rooms.merge("LUGIA"=>rooms["LUGIA"].merge("role"=>"BELL_TOWER_ROOF")),
  rooms.merge("LUGIA"=>rooms["LUGIA"].merge("target"=>rooms["HOOH"]["target"])),
  rooms.merge("LUGIA"=>rooms["LUGIA"].merge("return_to"=>[1996, 2, 3, 8])),
  rooms.merge("LUGIA"=>rooms["LUGIA"].merge("native_review_sha256"=>rooms["HOOH"]["native_review_sha256"]))
]
mutations.each do |bad_rooms|
  bad = JSON.generate(review.merge("rooms"=>bad_rooms))
  check(call.call(reviewed_bytes: bad, approved_sha256: Digest::SHA256.hexdigest(bad)) == :sealed_no_native_review,
        "invalid room binding")
end
check(Marshal.dump(base) == before, "input state mutated")
puts "JOHTO_J17_J20_MASCOT_PAIR_CONTRACT_OK paths=4 rooms=2 shared_returns=1 mounted=0 writes=0"
