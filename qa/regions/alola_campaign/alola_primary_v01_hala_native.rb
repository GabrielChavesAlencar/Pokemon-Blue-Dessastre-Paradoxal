# frozen_string_literal: true
require_relative "alola_primary_v01_lillie_native"
require_relative "alola_route01_primary_hala_event"

module AlolaPrimaryV01HalaProbe
  HA=BlueAlolaFirstHauPrimary
  HALA=BlueAlolaPrimaryHalaHandoff
  REWARD=BlueAlolaPrimaryNebbyReward
  DEX=BlueAlolaPrimaryIkiPokedex
  MARK="ALOLA_PRIMARY_V01_HALA_HANDOFF_INVITATION_NATIVE_OK"
  REOPEN="ALOLA_PRIMARY_V01_HALA_INVITATION_REOPEN_OK"

  def self.action(expected)
    scene=$game_map.events[3]
    HA.need(HA.position==[6000,17,2] && [[1,2,3,4,6],[1,2,3,4,5,6]].include?($game_map.events.keys.sort) && scene,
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

  def self.dex_visible?
    visible=false
    MenuHandlers.each_available(:pause_menu) { |option,_data,_name| visible=true if option==:pokedex }
    visible
  end

  def self.dex_action(expected)
    AlolaHomeNative.step(2,DEX::V01_PLACE)
    ev=$game_map.events.fetch(6)
    $game_player.turn_generic(6)
    dex=$player.pokedex
    before=Marshal.dump([dex,$player.party,$bag])
    DEX.clear
    HA.need($game_player.check_event_trigger_there([0]) && ev.starting,"Iki Pokédex did not start on Action")
    limit=System.uptime+20
    while ev.starting || pbMapInterpreter.running?
      Graphics.update
      ::Input.update
      $scene.update
      HA.need(System.uptime<limit,"Iki Pokédex interaction timed out")
    end
    HA.need(DEX.last_result==expected && HA.position==DEX::V01_PLACE,
      "Iki Pokédex expected #{expected}, got #{DEX.last_result.inspect}")
    HA.need(dex.equal?($player.pokedex) && before==Marshal.dump([dex,$player.party,$bag]),
      "Pokédex delivery changed history, party or stock")
    AlolaHomeNative.step(8,[6000,17,2])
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
    dex_lines=[]
    DEX.define_singleton_method(:announce) { |line| dex_lines << line }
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
        HA.need($player.has_pokedex.equal?(false) && !dex_visible? &&
          !$PokemonGlobal.instance_variable_get(DEX::FIELD),"Pokédex already unlocked before Hala's report")
        dex_action(:unavailable)
        HA.need(!dex_visible? && dex_lines.empty?,"unreported rescue activated the Pokédex")
        old=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
        $PokemonGlobal.instance_variable_set(REWARD::FIELD,nil)
        action(:unavailable)
        HA.need(lines.empty? && REWARD.inventory==haul &&
         !$PokemonGlobal.instance_variable_get(HALA::FESTIVAL_FIELD),"Hala accepted an unverified item")
        $PokemonGlobal.instance_variable_set(REWARD::FIELD,old)
        action(:reported)
        action(:pokedex_pending)
        HA.need(!$PokemonGlobal.instance_variable_get(HALA::FESTIVAL_FIELD),"invitation skipped the Pokédex")
        dex_action(:received)
        receipt=$PokemonGlobal.instance_variable_get(DEX::FIELD)
        dex_action(:already_received)
        HA.need(DEX.owned_record? && dex_visible? && dex_lines==[DEX::TEXT] &&
          receipt.equal?($PokemonGlobal.instance_variable_get(DEX::FIELD)),"native Pokédex not unlocked exactly once")
        action(:festival_invited)
        action(:festival_loan_declined)
        HA.need(REWARD.state==:reported && REWARD.inventory==haul && haul[:SPARKLINGSTONE]==1 &&
          HALA.loan_owner && !$PokemonGlobal.instance_variable_get(HALA::LOAN_FIELD) &&
          lines==[HALA::TEXT,HALA::POKEDEX_TEXT,HALA::FESTIVAL_TEXT],"handoff changed items or duplicated invitation")
      end
      HA.need(File.binread(slot)==bytes && Dir.empty?(fence) && Game.save("File A",safe:true),
        "unexpected Hala save write")
    else
      marker=REOPEN
      HA.need(phase=="hala_v01_cold" && REWARD.state==:reported && $bag.quantity(:SPARKLINGSTONE)==1 &&
        HA.position==[6000,17,2] && HALA.loan_owner,"save did not reopen with the right invitation")
      AlolaPrimaryV01HauProbe.scene(fence) do
        HA.need(DEX.owned_record? && dex_visible?,"cold load lost the Iki Pokédex or menu")
        dex_action(:already_received)
        action(:festival_loan_declined)
      end
      HA.need(lines.empty? && dex_lines.empty? && Dir.empty?(fence) && File.binread(slot)==bytes &&
        $bag.quantity(:SPARKLINGSTONE)==1 && !File.exist?("Data/Map6029.rxdata"),
        "cold Hala check altered invitation, inventory or Ruins access")
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6000,1].join(","))
    puts marker
  end
end
