# frozen_string_literal: true
require_relative "alola_primary_v01_outskirts_native"
require_relative "alola_primary_v01_outskirts_center"

module AlolaPrimaryV01OutskirtsCenterProbe
  C=BlueAlolaV01OutskirtsCenter
  E=BlueAlolaV01Eclipse
  A=BlueAlolaFirstHauPrimary
  H=BlueAlolaPrimaryHalaHandoff
  O=AlolaPrimaryV01OutskirtsProbe
  N=AlolaHomeNative
  S=AlolaPrimaryV01HauProbe
  MARK="ALOLA_PRIMARY_V01_OUTSKIRTS_CENTER_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_OUTSKIRTS_CENTER_REOPEN_OK"

  def self.leg(tag)
    File.readlines("Data/alola-primary-v01-center-#{tag}.csv",chomp:true).each do |line|
      d,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[id,x,y])
    end
  end

  def self.action(id,dir,from,to,face: nil)
    ids=from[0]==6010 ? [1,2,3,4,5,6,7,8,9,10,11,101,102,103] : [1,2,3]
    event=$game_map.events.fetch(id)
    A.need(A.position==from && $game_map.events.keys.sort==ids && N.idle?,"wrong Centre action approach")
    $game_player.turn_generic(dir)
    A.need($game_player.check_event_trigger_there([0]) && event.starting,"Centre event #{id} did not start")
    deadline=System.uptime+25
    stable=0
    while stable<3
      Graphics.update
      ::Input.update
      $scene.update
      A.need(System.uptime<deadline,"wrong Centre transfer from #{from.inspect} to #{to.inspect}: #{A.position.inspect}")
      stable=(A.position==to && N.idle?) ? stable+1 : 0
    end
    A.need(!face || $game_player.direction==face,"wrong Centre destination facing")
  end

  def self.checkpoint
    g=$PokemonGlobal
    [g.pokecenterMapId,g.pokecenterX,g.pokecenterY,g.pokecenterDirection]
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"wrong Centre profile")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"Centre source save failed validation")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    AlolaIkiSeamSaveBoundary.install!
    lines=[]
    C.define_singleton_method(:tell) { |line| lines << line }
    A.need(E.witnessed? && O.owned_records&.keys&.sort==[8,9,10] &&
      $bag.quantity(:AWAKENING)==1 && !File.exist?("Data/Map6029.rxdata") &&
      !File.exist?("Data/Map6030.rxdata"),"Centre requires authentic history and closed later routes")
    stock=H::REWARD.inventory
    if phase=="outskirts_center_v01"
      A.need(A.position==[6010,61,55] && !C.visited?,"Centre proof must start after Natasha")
      accepted=false
      C.define_singleton_method(:heal_prompt) { accepted }
      S.scene(box) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        leg("route")
        prior=$PokemonGlobal.instance_variable_get(E::FIELD)
        $PokemonGlobal.instance_variable_set(E::FIELD,nil)
        action(11,8,C::OUT,C::OUT)
        A.need(C.outcome==:wait_for_eclipse && !C.visited? && lines.empty?,"Centre accepted missing eclipse")
        $PokemonGlobal.instance_variable_set(E::FIELD,prior)
        action(11,8,C::OUT,C::ENTRY,face:8)
        A.need(C.outcome==:entering && !C.visited?,"visitation was granted without real Lillie")
        leg("lillie")
        action(2,8,C::TUTORIAL,C::TUTORIAL)
        A.need(C.outcome==:visited && C.visited? && lines.size==1,"Lillie visit not recorded")
        action(2,8,C::TUTORIAL,C::TUTORIAL)
        A.need(C.outcome==:already_visited && lines.size==1,"Lillie introduction repeated")
        leg("nurse")
        mon=$player.party.first
        move=mon.moves.first
        mon.hp=1
        mon.status=:PARALYSIS
        move.pp=0
        old=checkpoint
        action(3,8,C::COUNTER,C::COUNTER)
        A.need(C.outcome==:declined && checkpoint==old && [mon.hp,mon.status,move.pp]==[1,:PARALYSIS,0],
          "declining care modified the field")
        accepted=true
        action(3,8,C::COUNTER,C::COUNTER)
        A.need(C.outcome==:healed && [mon.hp,mon.status,move.pp]==[mon.totalhp,:NONE,move.total_pp] &&
          checkpoint==[*C::COUNTER,8] && lines.size==2 && H::REWARD.inventory==stock,
          "native recovery did not restore HP/status/PP or checkpoint")
      end
      A.need(File.binread(slot)==bytes && Dir.empty?(box) && Game.save("File A",safe:true),
        "Centre save wrote outside its isolated proof")
      marker=MARK
    else
      A.need(phase=="outskirts_center_v01_cold" && A.position==C::COUNTER && C.visited? &&
        checkpoint==[*C::COUNTER,8],"Centre visit or native checkpoint vanished")
      S.scene(box) do
        leg("back")
        action(1,2,C::ENTRY,C::OUT,face:2)
      end
      A.need(File.binread(slot)==bytes && Dir.empty?(box) && H::REWARD.inventory==stock &&
        lines.empty? && checkpoint==[*C::COUNTER,8],"leaving Centre altered stock or saved progress")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,A.position[0],1].join(","))
    puts marker
  end
end
