# Static hosted fixture. No actual game, start acceptance, file mutation or save.
require ARGV.fetch(0)
M = BlueMapIDLabRegionalStart

def check(v, msg)
  raise msg unless v
end

opts = {"revision"=>"a" * 40, "lab_id"=>"BlueMapIDLabWindows-v1",
        "compiled_map_sha256"=>"b" * 64, "catalog_sha256"=>"c" * 64, "apply_pending"=>false,
        "open_trigger_clear"=>true, "out_and_back_walkable"=>true}.freeze
expected = {"JOHTO"=>[1002,13,35,2], "HOENN"=>[2000,10,10,2], "SINNOH"=>[3002,18,18,2]}
expected.each do |region, point|
  c = M.candidate(region)
  check(c["arrival"] == point, "source-proven outdoor arrival drift")
  check(c["agent"][0..1] == point[0..1] && c["agent"][2] == point[2]+1, "agent square")
  check(c.frozen? && c["arrival"].frozen? && c["name"].frozen?, "immutable plan")
  check(!M.available?(region), "proof default must be sealed")
  p = c.merge("mode"=>M::MODE, "region"=>region, "revision"=>opts["revision"],
              "compiled_map_sha256"=>opts["compiled_map_sha256"], "catalog_sha256"=>opts["catalog_sha256"],
              "witnesses"=>M::WITNESSES.to_h { |key| [key, true] })
  fixture = ->(e, st=opts) do
    wire = JSON.generate(e)
    {reviewed_bytes: wire, approved_sha256: Digest::SHA256.hexdigest(wire), runtime: st}
  end
  inert = fixture.call(p)
  check(M.approved_spawn(region, **inert) == point, "complete synthetic contract")
  check(!M.available?(region, **inert.merge(approved_sha256: "f"*64)), "wrong SHA")
  check(!M.available?(region, **fixture.call(p, opts.merge("revision"=>"d"*40))), "wrong runtime revision")
  check(!M.available?(region, **fixture.call(p, opts.merge("compiled_map_sha256"=>"d"*64))), "wrong native map")
  check(!M.available?(region, **fixture.call(p, opts.merge("catalog_sha256"=>"d"*64))), "wrong index")
  check(!M.available?(region, **fixture.call(p, opts.merge("apply_pending"=>true))), "pending build")
  check(!M.available?(region, **fixture.call(p, opts.merge("open_trigger_clear"=>false))), "opening occupied")
  check(!M.available?(region, **fixture.call(p, opts.merge("out_and_back_walkable"=>false))), "no safe exit")
  check(!M.available?(region, **fixture.call(p.merge("mode"=>"REGIONAL_TRAVEL"))), "travel is NOT a new start")
  check(!M.available?(region, **fixture.call(p.merge("region"=>"DECADES"))), "foreign start")
  check(!M.available?(region, **fixture.call(p.merge("arrival"=>[point[0].to_f, *point[1..3]]))), "non-integer spawn")
  check(!M.available?(region, **fixture.call(p.merge("arrival"=>c["agent"]))), "agent collision")
  check(!M.available?(region, **fixture.call(p.merge("arrival"=>[2004,25,6,2]))), "unverified Hoenn bedroom")
  check(!M.available?(region, **fixture.call(p.merge("arrival"=>[3001,5,5,2]))), "unverified Sinnoh house")
  check(!M.available?(region, **fixture.call(p.merge("arrival"=>[674,6,7,2]))), "legacy Johto")
  check(!M.available?(region, **fixture.call(p.merge("starter_roster"=>%w[PIKACHU]))), "wrong starter roster")
  M::WITNESSES.each do |w|
    check(!M.available?(region, **fixture.call(p.merge("witnesses"=>p["witnesses"].merge(w=>1)))), "weak proof: #{w}")
  end
  dup = inert[:reviewed_bytes].sub('"region":', '"region":"FOREIGN","region":')
  check(!M.available?(region, **inert.merge(reviewed_bytes: dup, approved_sha256: Digest::SHA256.hexdigest(dup))),
        "duplicate field accepted")
end
%w[DECADES KANTO UNOVA KALOS].each do |other|
  check(M.candidate(other).nil? && !M.available?(other), "outside this detached three-start scope")
end
puts "MAPID_FIVE_STARTS_SOURCE_ONLY ready_without_proof=0 native_start_proofs=0 travel_candidates=3 synthetic_paths=3"
