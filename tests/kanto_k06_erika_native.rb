# Native smoke test for a disposable Game.exe fixture. Trainer outcome only is stubbed.
module KantoK06ErikaNative
  C = KantoNativeCheck
  N = KantoK05CityNativeCheck
  def self.check(value, msg)
    raise "Erika QA: #{msg}" unless value
  end

  def self.run
    SaveData.initialize_bootup_values
    spawn = BlueRegionStart.kanto_spawn
    check(BlueRegionStart.kanto_compact_maps(spawn)&.size == 182, "managed registry not ready")
    check(BlueRegionStart.request_initial("KANTO"), "ordinary new-game entry unavailable")
    Game.start_new
    check(BlueKantoPilot.kanto_current?, "native new game did not enter Kanto")
    $player.party.replace([Pokemon.new(:BULBASAUR,20)])
    $game_system.encounter_disabled = true
    Object.send(:define_method,:pbMessage) { |*args| args[1].is_a?(Array) ? 0 : nil }
    Object.send(:define_method,:pbConfirmMessage) { |*args| true }
    badges = -> { BlueRegions.local_achievements(BlueKantoPilot.progress,"KANTO") }
    check(BlueRegionalPolicy.field_result(:CUT)==:badge,"Cut allowed before Cascade")
    BlueRegions.award(BlueKantoPilot.progress,"KANTO","BOULDER")
    BlueRegions.award(BlueKantoPilot.progress,"KANTO","CASCADE")
    check(badges.call.include?("CASCADE"),"fixture failed to establish the earlier story state")
    check(BlueRegionalPolicy.field_result(:CUT)==:hm,"Cut allowed without owning its HM")
    hm = [:HM01,:HMCUT].find { |id| GameData::Item.exists?(id) }
    check(hm && $bag.add(hm,1),"existing Cut HM unavailable")
    check($bag.has?(hm) && BlueRegionalPolicy.hm_owned?(:CUT),
          "given Cut HM not recognized by the runtime")
    supported = [:BULBASAUR,:CHARMANDER,:ODDISH,:BELLSPROUT,:PARAS,:RATTATA]
    roster = supported.select { |species| GameData::Species.exists?(species) }.
      map { |species| Pokemon.new(species,20) }
    observed = roster.map { |mon| [mon.species,mon.respond_to?(:compatible_with_move?) &&
                            mon.compatible_with_move?(:CUT)] }
    puts "K06 Erika Cut: hm=#{hm} owned=#{BlueRegionalPolicy.hm_owned?(:CUT)} " +
         "initial=#{BlueRegionalPolicy.field_result(:CUT)} compiled=#{observed.inspect}"
    competent = roster.find { |mon| mon.respond_to?(:compatible_with_move?) && mon.compatible_with_move?(:CUT) }
    check(competent,"compiled roster has no compatible Cut candidate")
    if GameData::Species.exists?(:MAGIKARP)
      other = Pokemon.new(:MAGIKARP,20)
      check(!other.compatible_with_move?(:CUT),"known ineligible negative fixture became compatible")
      $player.party.replace([other])
      check(BlueRegionalPolicy.field_result(:CUT)==:pokemon,"ineligible party incorrectly unlocked Cut")
    end
    $player.party.replace([competent])
    check(BlueRegionalPolicy.eligible_pokemon?(competent,:CUT),"chosen party member is not eligible")
    actual=BlueRegionalPolicy.field_result(:CUT)
    check(actual==:allowed,"Cut failed with Cascade, recognized HM, verified party: #{actual}")
    check(!badges.call.include?("RAINBOW"),"Cut improperly tied to or granted Rainbow")
    city,gym=[114,124].map { |source| BlueKantoPilot.kanto_map_id(source) }
    check(city && gym && city!=gym,"published City/Gym registry missing")
    N.door!(city,gym,3,[11,36],[6,18])
    check($game_map.map_id==gym,"City door did not reach the gym")
    check(BlueKantoPilot.starter.nil?,"new fixture unexpectedly started with a registered starter")
    # Persist the earlier choice in the synthetic save, as K03-E native QA does.
    BlueKantoPilot.progress["pilot_starter"]="BULBASAUR"
    check(BlueKantoPilot.starter==:BULBASAUR,"fixture failed to register an earlier starter choice")
    check(GameData::Trainer.exists?(:BLUE_KANTO_LEADER_ERIKA,"Erika",0),"Erika's compiled battle is missing")
    calls=0
    TrainerBattle.define_singleton_method(:start) do |type,name,version=0|
      GameData::Trainer.get(type,name,version)
      raise "Erika QA: unexpected battle identity" unless type==:BLUE_KANTO_LEADER_ERIKA && name=="Erika"
      calls+=1
      calls==2
    end
    battle = -> { BlueKantoPilot.battle(:BLUE_KANTO_LEADER_ERIKA,"Erika","KANTO_124_001") }
    lost=battle.call
    check(calls==1 && lost==false,"first battle did not reach the controlled native loss")
    check(!badges.call.include?("RAINBOW"),"loss unexpectedly granted Rainbow")
    check(battle.call==true && calls==2,"retry did not reach the controlled native victory")
    check(badges.call.count("RAINBOW")==1,"win did not grant exactly one Rainbow")
    battle.call
    check(calls==2 && badges.call.count("RAINBOW")==1,"repeat triggered another battle/reward")
    N.door!(gym,city,5,[6,18],[11,36])
    check($game_map.map_id==city,"Gym exit did not return to Celadon")
    slot="K06 Erika Native CI"
    path=SaveData.get_full_path(slot)
    check(!File.exist?(path),"disposable save slot already exists")
    begin
      check(Game.save(slot) && File.file?(path),"could not write disposable save")
      C.reload_native_slot(path)
      check($game_map.map_id==city && badges.call.count("RAINBOW")==1 &&
            BlueKantoPilot.progress["pilot_wins"].include?("KANTO_124_001") &&
            BlueRegionalPolicy.field_result(:CUT)==:allowed,"reopen lost Rainbow, eligibility or city")
    ensure
      File.delete(path) if File.file?(path)
    end
    File.write("Data/blue-k06-erika-native-proof.txt","KANTO_K06_ERIKA_CONTROLLED_GAME_EXE_OK\n")
  end
end
