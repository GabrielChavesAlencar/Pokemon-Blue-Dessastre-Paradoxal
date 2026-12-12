# frozen_string_literal: true
require_relative "alola_primary_v01_hauoli_north_native"

module AlolaPrimaryV01Route02SeamProbe
  X=BlueAlolaV01HauoliNorth
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  Y=AlolaPrimaryV01SchoolyardProbe
  N=AlolaHomeNative
  HAUOLI=[6001,11,1].freeze
  ROUTE=[6011,13,34].freeze
  # Offline census of the approved matrix and stock Kanto terrain. No tables
  # activate in this phase: this asserts the motor sees exactly the same cells.
  GRASS=[[34,2], [35,2], [36,2], [37,2], [34,3], [23,7], [28,12], [29,12], [17,23], [15,24], [16,24], [17,24], [15,25], [16,25], [17,25], [16,26], [17,26], [9,27], [10,27], [17,27], [8,28], [9,28], [10,28], [9,29], [10,29], [10,30]].map(&:freeze).freeze
  MARK="ALOLA_PRIMARY_V01_APPROVED_ROUTE2_ROUNDTRIP_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_APPROVED_ROUTE2_REOPEN_OK"

  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-route2-seam-#{tag}.csv",chomp:true).each do |row|
      d,id,x,y=row.split(",").map { |s| Integer(s) }
      N.step(d,[id,x,y])
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Route2 save outside QA")
    prior=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"Route2 predecessor invalid")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    AlolaIkiSeamSaveBoundary.install!
    inventory=BlueAlolaPrimaryHalaHandoff::REWARD.inventory
    unopened=[6012,6032,6033,6034,6035]
    A.need(X.ready? && unopened.none? { |id| File.exist?("Data/Map#{id}.rxdata") },
      "Route2 opened without the second Tauros proof or installed an unstaged exit")
    if phase=="route2_seam_v01"
      A.need(A.position==HAUOLI,"Route2 did not start from the north save")
      H.scene(box) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        stored=$PokemonGlobal.instance_variable_get(X::FIELD)
        $PokemonGlobal.instance_variable_set(X::FIELD,nil)
        Y.action(14,8,HAUOLI,HAUOLI,8)
        A.need(!X.ready? && A.position==HAUOLI,"Route2 offered early passage")
        $PokemonGlobal.instance_variable_set(X::FIELD,stored)
        Y.action(14,8,HAUOLI,ROUTE,8)
        A.need([$game_map.width,$game_map.height]==[40,36] && $game_map.events.keys==[1],
          "Route2 did not mount approved dimensions or had extra events")
        observed=(0...36).flat_map do |y|
          (0...40).select { |x| $game_map.terrain_tag(x,y).land_wild_encounters }.map { |x| [x,y] }
        end
        A.need(observed==GRASS,"Route2 native terrain census differs: missing=#{GRASS-observed}, extra=#{observed-GRASS}")

        %w[beach cemetery berries verdant route3].each do |site|
          # Each outward-and-return proof starts from a disposable counter.
          # Pinned Auto Multi Save triggers at 300 cumulative steps; this
          # sequence walks over 300 in total, with at most 112 per round trip.
          # Keep the original callback and deny any unapproved writes.
          $player.autosave_steps=0
          walk(site)
          A.need(A.position[0]==6011 && $game_map.events.keys==[1],"Route2 side exit unexpectedly active")
          walk(site+"-back")
        end
        Y.action(1,2,ROUTE,HAUOLI,2)
        Y.action(14,8,HAUOLI,ROUTE,8)
      end
      A.need(File.binread(slot)==prior && Dir.empty?(box) &&
        BlueAlolaPrimaryHalaHandoff::REWARD.inventory==inventory && Game.save("File A",safe:true),
        "Route2 round trip wrote an unrelated save or item")
      marker=MARK
    else
      A.need(phase=="route2_seam_v01_cold" && A.position==ROUTE && $game_player.direction==8,
        "Route2 entry direction not saved")
      H.scene(box) { Y.action(1,2,ROUTE,HAUOLI,2) }
      A.need(File.binread(slot)==prior && Dir.empty?(box) && X.ready? &&
        BlueAlolaPrimaryHalaHandoff::REWARD.inventory==inventory,"cold entry altered unrelated state")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,A.position[0],1].join(","))
    puts marker
  end
end
