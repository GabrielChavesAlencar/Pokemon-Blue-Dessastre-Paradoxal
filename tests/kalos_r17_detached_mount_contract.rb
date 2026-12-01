require "digest/sha2"
require_relative "../qa/kalos_r17/mount_contract"

# Test-only stand-ins. No actual source file, hash, authorization or
# reviewed native input can be declared using this test.
Guard = QaKalosR17MountContract
def expect(value, label)
  raise "R17 detached decision failed: #{label}" unless value
end

witnesses = Guard::WITNESSES.to_h { |name| [name, Digest::SHA256.hexdigest("fixture-only-#{name}")] }.freeze
frame = {region: :KALOS, symbol: :R17_TRILHA_BAIXA, actor_identity: Object.new,
         map_identity: Object.new, binding_identity: Object.new, frost_cavern_rescued: true,
         idle: true, stock_vehicle: :none, position: [29, 17], direction: 6,
         surface: :verified_dry_anchor}.freeze
step = {position: [30, 17], map_identity: frame[:map_identity],
        binding_identity: frame[:binding_identity], surface: :verified_mount_snow,
        obstruction: :none}.freeze
rock = step.merge(kind: :reviewed_r17_breakable_rock, already_broken: false).freeze

expect(Guard.request_mount(frame).reason == :missing_detached_witnesses, "no assets/terrain => closed")
expect(Guard.request_mount(frame, witnesses: {}).result == :blocked, "empty receipt is not evidence")
expect(Guard.request_mount(frame, witnesses: {"map_binding" => "x", :rider_graphics => "y"}).result == :blocked,
       "malformed mixed witness keys denied")
expect(Guard.request_mount(frame, witnesses: witnesses.merge(snow_terrain: "Ice")).result == :blocked,
       "stock Ice string cannot replace a witness hash")
expect(Guard.request_mount(frame.merge(frost_cavern_rescued: false), witnesses: witnesses).result == :blocked,
       "before rescue")
expect(Guard.request_mount(frame.merge(frost_cavern_rescued: 1), witnesses: witnesses).result == :blocked,
       "truthy non-receipt cannot unlock")
expect(Guard.request_mount(frame.merge(region: :KANTO), witnesses: witnesses).result == :blocked, "foreign region")
expect(Guard.request_mount(frame.merge(stock_vehicle: :surf), witnesses: witnesses).result == :blocked,
       "never repurpose Surf")
expect(Guard.request_mount(frame.merge(stock_vehicle: :bike), witnesses: witnesses).result == :blocked,
       "never repurpose bicycle")
expect(Guard.request_mount(frame.merge(idle: false), witnesses: witnesses).result == :blocked, "busy actor")
expect(Guard.request_mount(frame.merge(position: [30, 17]), witnesses: witnesses).result == :blocked, "snow mount denied")
review = Guard.request_mount(frame, witnesses: witnesses)
expect(review.result == :detached_candidate_only && review.session.frozen?, "dry anchor fixture classification")
session = review.session
expect(Guard.request_snow_step(frame, nil, witnesses: witnesses, target: step).result == :blocked,
       "cannot walk into deep snow")
expect(Guard.request_snow_step(frame, session, witnesses: witnesses, target: step).result == :detached_candidate_only,
       "reviewed terrain, same actor/map and cardinal target in fixture")
expect(Guard.request_snow_step(frame, session, witnesses: witnesses,
                             target: step.merge(surface: :ice)).result == :blocked, "normal ice not deep snow")
expect(Guard.request_snow_step(frame, session, witnesses: witnesses,
                             target: step.merge(obstruction: :npc)).result == :blocked, "obstruction not overridden")
expect(Guard.request_snow_step(frame, session, witnesses: witnesses,
                             target: step.merge(position: [31, 18])).result == :blocked, "no jump/diagonal")
expect(Guard.request_snow_step(frame, session, witnesses: witnesses,
                             target: step.merge(map_identity: Object.new)).result == :blocked, "target map changed")
expect(Guard.request_snow_step(frame.merge(actor_identity: Object.new), session,
                             witnesses: witnesses, target: step).result == :blocked, "actor after reload changed")
expect(Guard.request_snow_step(frame.merge(binding_identity: Object.new), session,
                             witnesses: witnesses, target: step).result == :blocked, "proof revision changed")
expect(Guard.request_snow_step(frame, session, witnesses: witnesses.merge(snow_terrain: "1" * 64),
                             target: step).result == :blocked, "witness hashes changed")
expect(Guard.request_rock_action(frame, session, witnesses: witnesses, rock: rock).result == :detached_candidate_only,
       "only the reviewed facing event in fixture")
expect(Guard.request_rock_action(frame, session, witnesses: witnesses,
                               rock: rock.merge(already_broken: true)).result == :blocked, "no repeated rock reward")
expect(Guard.request_rock_action(frame, session, witnesses: witnesses,
                               rock: rock.merge(kind: :kanto_rock)).result == :blocked, "unrelated rock")
expect(Guard.request_dismount(frame.merge(position: [30, 17], surface: :verified_mount_snow),
                              session, witnesses: witnesses).result == :blocked, "no dismount in snow")
out = Guard.request_dismount(frame, session, witnesses: witnesses)
expect(out.result == :detached_candidate_only && out.session.nil?, "safe local dismount classification")

puts "KALOS_R17_DETACHED_MOUNT_CONTRACT_OK (fictional fixture witnesses; no activation)"
