# frozen_string_literal: true
require_relative "alola_primary_v01_school_story_native"
require_relative "alola_primary_v01_school_exit"

module AlolaPrimaryV01SchoolExitProbe
  X=BlueAlolaV01SchoolExit
  A=BlueAlolaFirstHauPrimary
  S=AlolaPrimaryV01SchoolStoryProbe
  H=AlolaPrimaryV01HauProbe
  Y=AlolaPrimaryV01SchoolyardProbe
  C=BlueAlolaV01OutskirtsCenter
  W=AlolaPrimaryV01OutskirtsCenterProbe
  N=AlolaHomeNative
  MARK="ALOLA_PRIMARY_V01_SCHOOL_DEPARTURE_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_SCHOOL_DEPARTURE_REOPEN_OK"
  TAUROS_AT=[6010,4,54].freeze
  HALA_AT=[6010,5,55].freeze
  ILIMA_AT=[6095,18,26].freeze
  LILLIE_AT=[6030,26,24].freeze

  def self.leg(tag)
    File.readlines("Data/alola-primary-v01-school-exit-#{tag}.csv",chomp:true).each do |line|
      d,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[id,x,y])
    end
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"bad departure test profile")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"bad departure test save")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    AlolaIkiSeamSaveBoundary.install!
    lines=[]
    X.define_singleton_method(:say) { |m| lines << m }
    A.need(C.visited? && W.checkpoint==[*C::COUNTER,8] &&
      !File.exist?("Data/Map6001.rxdata"),"departure loaded the City or lost the Centre")
    bag=BlueAlolaPrimaryHalaHandoff::REWARD.inventory
    if phase=="school_exit_v01"
      A.need(A.position==S::EMILY && X.policy&.stage==:ilima_intro && !X.ready?,"needs Emily's real win and prize")
      agreed=false
      X.define_singleton_method(:pet?) { agreed }
      H.scene(box) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        leg("emily-ilima")
        old=$PokemonGlobal.instance_variable_get(X::EMILY_DELTA)
        $PokemonGlobal.instance_variable_set(X::EMILY_DELTA,nil)
        Y.action(7,8,ILIMA_AT,ILIMA_AT,8)
        A.need(X.outcome==:no_story && lines.empty? && !X.ready?,"Ilima accepted unauthenticated reward")
        $PokemonGlobal.instance_variable_set(X::EMILY_DELTA,old)
        Y.action(7,8,ILIMA_AT,ILIMA_AT,8)
        A.need(X.policy&.stage==:lillie_departure && lines.size==1,"Ilima did not hand off to Lillie")
        leg("ilima-stairs")
        Y.action(4,6,S::UPSTAIRS,AlolaPrimaryV01SchoolEntryProbe::STAIRS,4)
        leg("school-front")
        Y.action(2,2,S::INSIDE_FRONT,S::YARD_FRONT,2)
        leg("front-lillie")
        Y.action(9,2,LILLIE_AT,LILLIE_AT,2)
        A.need(X.policy&.stage==:hala_tauros_request && lines.size==2,"Lillie departure did not get recorded")
        leg("lillie-exit")
        Y.action(1,2,Y::ENTRY,Y::OUT,2)
        leg("route-tauros-first")
        Y.action(14,4,TAUROS_AT,TAUROS_AT,4)
        A.need(X.outcome==:wait_for_prior && !X.ready? && !$game_player.passable?(4,54,4),
          "Tauros cleared before Hala")
        leg("tauros-hala")
        Y.action(13,8,HALA_AT,HALA_AT,8)
        A.need(X.policy&.stage==:tauros_cleared && lines.size==3,"Hala request not registered")
        leg("hala-tauros")
        Y.action(14,4,TAUROS_AT,TAUROS_AT,4)
        A.need(X.outcome==:declined && !X.ready? && !$game_player.passable?(4,54,4),"declining removed the Tauros block")
        agreed=true
        Y.action(14,4,TAUROS_AT,TAUROS_AT,4)
        A.need(X.outcome==:cleared && X.ready? && $game_player.passable?(4,54,4) && lines.size==4,
          "Hala/Tauros sequence did not clear exactly once")
        N.step(4,[6010,3,54])
        A.need(!$game_player.passable?(3,54,4),"Hauoli opened early")
        N.step(6,TAUROS_AT)
      end
      A.need(File.binread(slot)==bytes && Dir.empty?(box) && BlueAlolaPrimaryHalaHandoff::REWARD.inventory==bag &&
        Game.save("File A",safe:true),"departure proof rewrote prior stock or unsafe save")
      marker=MARK
    else
      A.need(phase=="school_exit_v01_cold" && A.position==TAUROS_AT && X.ready?,"Tauros sequence did not reopen")
      H.scene(box) do
        N.step(4,[6010,3,54])
        A.need(!$game_player.passable?(3,54,4),"Hauoli opened in cold replay")
        N.step(6,TAUROS_AT)
      end
      A.need(File.binread(slot)==bytes && Dir.empty?(box) && lines.empty? && W.checkpoint==[*C::COUNTER,8] &&
        BlueAlolaPrimaryHalaHandoff::REWARD.inventory==bag,"departure reopen changed unrelated state")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,A.position[0],1].join(","))
    puts marker
  end
end
