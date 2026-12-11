# frozen_string_literal: true
require_relative "alola_primary_v01_lillie_native"
require_relative "alola_route01_primary_hala_event"

module AlolaPrimaryV01HalaProbe
  HA=BlueAlolaFirstHauPrimary
  HALA=BlueAlolaPrimaryHalaHandoff
  REWARD=BlueAlolaPrimaryNebbyReward
  MARK="ALOLA_PRIMARY_V01_HALA_HANDOFF_INVITATION_NATIVE_OK"
  REOPEN="ALOLA_PRIMARY_V01_HALA_INVITATION_REOPEN_OK"

  def self.action(expected)
    scene=$game_map.events[3]
    HA.need(HA.position==[6000,17,2] && [[1,2,3,4],[1,2,3,4,5]].include?($game_map.events.keys.sort) && scene,
      "wrong Hala scene or position")
    HALA.clear
    $game_player.turn_generic(6)
    HA.need($game_player.check_event_trigger_there([0]) && scene.starting,"Hala Action did not start")
    deadline=System.uptime+20
    while scene.starting || pbMapInterpreter.running?
      Graphics.update
      ::Input.update
      $scene.update
      HA.need(System.uptime<deadline,"Hala conversation timed out")
    end
    HA.need(HALA.last_result==expected && HA.position==[6000,17,2],
      "Hala expected #{expected}, got #{HALA.last_result.inspect}")
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    HA.need(File.dirname(slot).downcase==saves.downcase && Dir.children(saves)==[File.basename(slot)],
      "Hala phase must use only the scratch slot")
    bytes=File.binread(slot)
    data=SaveData.read_from_file(slot)
    HA.need(SaveData.valid?(data),"Hala scratch slot invalid")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    AlolaIkiSeamSaveBoundary.install!
    lines=[]
    HALA.define_singleton_method(:announce) { |line| lines << line }
    HALA.define_singleton_method(:confirm_loan) { false }
    marker=MARK
    if phase=="hala_v01"
      HA.need(HA.position==AlolaNebbyRescue::V01_APPROACH && REWARD.state==:received,
        "missing actual Nebby rescue receipt")
      AlolaPrimaryV01HauProbe.scene(fence) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        rows=File.readlines("Data/alola-primary-v01-hala-return.csv",chomp:true)
        HA.need(rows.length.between?(30,100),"unexpected Hala return length")
        rows.each do |row|
          d,map,x,y,f=row.split(",").map { |x| Integer(x) }
          AlolaHomeNative.step(d,[map,x,y])
          HA.need(f==0 || $game_player.direction==f,"Hala return transfer facing drifted")
        end
        haul=REWARD.inventory
        old=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
        $PokemonGlobal.instance_variable_set(REWARD::FIELD,nil)
        action(:unavailable)
        HA.need(lines.empty? && REWARD.inventory==haul &&
         !$PokemonGlobal.instance_variable_get(HALA::FESTIVAL_FIELD),"Hala accepted an unverified item")
        $PokemonGlobal.instance_variable_set(REWARD::FIELD,old)
        action(:reported)
        action(:festival_invited)
        action(:festival_loan_declined)
        HA.need(REWARD.state==:reported && REWARD.inventory==haul && haul[:SPARKLINGSTONE]==1 &&
          HALA.loan_owner && !$PokemonGlobal.instance_variable_get(HALA::LOAN_FIELD) &&
          lines==[HALA::TEXT,HALA::FESTIVAL_TEXT],"handoff changed items or duplicated invitation")
      end
      HA.need(File.binread(slot)==bytes && Dir.empty?(fence) && Game.save("File A",safe:true),
        "unexpected Hala save write")
    else
      marker=REOPEN
      HA.need(phase=="hala_v01_cold" && REWARD.state==:reported && $bag.quantity(:SPARKLINGSTONE)==1 &&
        HA.position==[6000,17,2] && HALA.loan_owner,"save did not reopen with the right invitation")
      AlolaPrimaryV01HauProbe.scene(fence) { action(:festival_loan_declined) }
      HA.need(lines.empty? && Dir.empty?(fence) && File.binread(slot)==bytes &&
        $bag.quantity(:SPARKLINGSTONE)==1 && !File.exist?("Data/Map6029.rxdata"),
        "cold Hala check altered invitation, inventory or Ruins access")
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6000,1].join(","))
    puts marker
  end
end
