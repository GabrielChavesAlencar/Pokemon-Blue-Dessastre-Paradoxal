# Called only by the approved Paldea A03q disposable hosted renderer.
module PaldeaA03qClavellBoot
  MOM=PaldeaA03pFirstMomBoot
  HOME=PaldeaA03lHomeNative
  INTRO=PaldeaA03nPhysicalIntro
  MARKER="MAPID_PALDEA_A03Q_MOM_THEN_CLAVELL_NATIVE_NO_WRITE_OK"

  def self.continue_after_mom(profile,nonce,saves,before)
    MOM.need(HOME.intro_ids.include?(452) && HOME::WALK.position==[8027,22,9] &&
      $game_player.direction==8 && MOM.protected==before && !pbMapInterpreter.running?,
      "verified Mom contact is not the predecessor of the Clavell approach")
    fixture=load_data("Data/blue-paldea-home-native-route.dat")
    detour=(23..25).map { |x| [6,x,9,true] }+(10..17).map { |y| [2,25,y,true] }+
      (22..24).to_a.reverse.map { |x| [4,x,17,true] }
    MOM.need(fixture.length==(HOME.intro_ids.include?(453) ? 4 : 3) && fixture[0]==HOME::ROWS && fixture[2]==detour,
      "wrong physical dry route from Mom to Clavell")
    result=HOME::WALK.walk(profile,"A03q kitchen to Clavell by clear aisle",detour)
    $game_player.turn_generic(8)
    MOM.need(result==[14,0] && HOME::WALK.position==[8027,22,17] && $game_player.direction==8 &&
      !INTRO.activate_one(451) && !INTRO.activate_one(453) &&
      !$game_player.check_event_trigger_there([0]) && !pbMapInterpreter.running?,
      "movement, next scene or Clavell's cold page was not isolated")
    MOM.sequential_gate(452) do
      MOM.need(INTRO.activate_one(452),"native Clavell Action did not complete and restore")
    end
    MOM.need(HOME::WALK.position==[8027,22,17] && $game_player.direction==8 &&
      !INTRO.activate_one(452) && !INTRO.activate_one(453) &&
      !$game_player.check_event_trigger_there([0]) && !pbMapInterpreter.running? &&
      !$game_map.events.values.any?(&:starting) && MOM.protected==before && Dir.empty?(saves),
      "second Action replayed, opened a new scene or altered protected state")
    if HOME.intro_ids.include?(453)
      return PaldeaA03rEquipmentBoot.continue_after_clavell(profile,nonce,saves,before)
    end
    File.binwrite(File.join(profile,"clavell-native-ok.txt"),
      [nonce,MARKER,29,14,1,2,"451,452","2 Use","no save or state mutation",
       "#{MOM::HOTFIX_SITE}:636","#{MOM::MESSAGES_PATH}:641"].join("\n")+"\n")
  end
end
