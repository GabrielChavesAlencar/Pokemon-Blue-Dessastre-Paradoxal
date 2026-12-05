# Only called after both earlier native conversations on the isolated hosted branch.
module PaldeaA03rEquipmentBoot
  MOM=PaldeaA03pFirstMomBoot
  HOME=PaldeaA03lHomeNative
  INTRO=PaldeaA03nPhysicalIntro
  MARKER="MAPID_PALDEA_A03R_MOM_CLAVELL_DESK_NATIVE_NO_WRITE_OK"

  def self.continue_after_clavell(profile,nonce,saves,before)
    MOM.need(HOME.intro_ids==[451,452,453] && HOME::WALK.position==[8027,22,17] &&
      $game_player.direction==8 && MOM.protected==before && !pbMapInterpreter.running?,
      "verified Clavell contact is not the predecessor of the bedroom return")
    fixture=load_data("Data/blue-paldea-home-native-route.dat")
    lower=(23..25).map { |x| [6,x,17,true] }+(9..16).to_a.reverse.map { |y| [8,25,y,true] }+
      (22..24).to_a.reverse.map { |x| [4,x,9,true] }+(23..26).map { |x| [6,x,9,true] }+
      (4..8).to_a.reverse.map { |y| [8,26,y,true] }
    upper=fixture[1].fetch("up")[2]
    MOM.need(fixture.length==4 && fixture[0]==HOME::ROWS && fixture[3]==[lower,upper] &&
      lower.size==23 && upper.size==20,"house stairs or equipment path differ")
    a=HOME::WALK.walk(profile,"A03r Clavell to lower stairs",lower)
    reverse,closed=HOME.reverse_stair_for_desk(profile)
    b=HOME::WALK.walk(profile,"A03r upper stair to bedroom desk",upper)
    $game_player.turn_generic(8)
    MOM.need([a,b,reverse,closed]==[[23,0],[20,0],1,2] && HOME::WALK.position==[8027,9,6] &&
      $game_player.direction==8 && HOME.table[9,5,1]==526 && !INTRO.activate_one(454) &&
      !$game_player.check_event_trigger_there([0]) && !pbMapInterpreter.running?,
      "wrong desk approach, stair transfer, cold refusals or next scene was allowed")
    MOM.sequential_gate(453) do
      MOM.need(INTRO.activate_one(453),"the stock native desk Action did not complete and restore")
    end
    MOM.need(!INTRO.activate_one(453) && !INTRO.activate_one(454) &&
      !$game_player.check_event_trigger_there([0]) && !pbMapInterpreter.running? &&
      !$game_map.events.values.any?(&:starting) && HOME::WALK.position==[8027,9,6] &&
      $game_player.direction==8 && HOME.table[9,5,1]==526 && MOM.protected==before && Dir.empty?(saves),
      "desk replayed, changed the room, armed the outside scene or altered protected state")
    File.binwrite(File.join(profile,"equipment-native-ok.txt"),
      [nonce,MARKER,29,14,23,20,2,4,"451,452,453","3 Use","no equipment, save or state mutation",
       "#{MOM::HOTFIX_SITE}:636","#{MOM::MESSAGES_PATH}:641","#{MOM::HOTFIX_SITE}:547 -> Section045:133"].join("\n")+"\n")
  end
end
