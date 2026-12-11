# frozen_string_literal: true
require_relative "alola_primary_v01_outskirts_center_native"

module AlolaPrimaryV01SchoolyardProbe
  C=BlueAlolaV01OutskirtsCenter
  W=AlolaPrimaryV01OutskirtsCenterProbe
  A=BlueAlolaFirstHauPrimary
  N=AlolaHomeNative
  S=AlolaPrimaryV01HauProbe
  SCHOOL=6030
  OUT=[6010,14,45].freeze
  ENTRY=[6030,26,27].freeze
  FRONT=[6030,26,14].freeze
  SIDE=[6030,8,12].freeze
  MARK="ALOLA_PRIMARY_V01_APPROVED_SCHOOLYARD_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_APPROVED_SCHOOLYARD_REOPEN_OK"
  def self.leg(tag)
    File.readlines("Data/alola-primary-v01-schoolyard-#{tag}.csv",chomp:true).each do |line|
      d,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[id,x,y])
    end
  end
  def self.action(id,dir,from,to,facing=nil,timeout:25)
    A.need(A.position==from && N.idle?,"wrong school Action approach")
    event=$game_map.events.fetch(id)
    $game_player.turn_generic(dir)
    A.need($game_player.check_event_trigger_there([0]) && event.starting,"school Action did not start")
    deadline=System.uptime+timeout
    stable=0
    while stable<3
      Graphics.update
      ::Input.update
      $scene.update
      A.need(System.uptime<deadline,"school Action #{id} did not finish: #{A.position.inspect} (event=#{event.starting}, interpreter=#{pbMapInterpreter.running?})")
      stable=(A.position==to && N.idle?) ? stable+1 : 0
    end
    A.need(!facing || $game_player.direction==facing,"unexpected school arrival facing")
  end
  def self.closed_door(dir,where)
    A.need(A.position==where && N.idle?,"unexpected School facade")
    $game_player.turn_generic(dir)
    A.need(!$game_player.check_event_trigger_there([0]),"unverified School interior opened")
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"wrong School save")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"School source save invalid")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    AlolaIkiSeamSaveBoundary.install!
    A.need(C.visited? && W.checkpoint==[*C::COUNTER,8] &&
      !File.exist?("Data/Map6001.rxdata") && !File.exist?("Data/Map6029.rxdata"),
      "School requires Centre visit and closed City/Ruins")
    if phase=="schoolyard_v01"
      A.need(A.position==C::COUNTER,"School source must be the proved Centre save")
      S.scene(box) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        W.leg("back")
        action(1,2,C::ENTRY,C::OUT,2)
        leg("approach")
        v=$PokemonGlobal.instance_variable_get(C::VISIT)
        $PokemonGlobal.instance_variable_set(C::VISIT,nil)
        action(12,8,OUT,OUT,8)
        $PokemonGlobal.instance_variable_set(C::VISIT,v)
        action(12,8,OUT,ENTRY,8)
        leg("front")
        closed_door(8,FRONT)
        leg("side")
        closed_door(8,SIDE)
      end
      A.need(File.binread(slot)==bytes && Dir.empty?(box) && Game.save("File A",safe:true),
        "Schoolyard allowed unrelated save writes")
      marker=MARK
    else
      A.need(phase=="schoolyard_v01_cold" && A.position==SIDE,"Schoolyard reopen was not inside the yard")
      S.scene(box) do
        leg("back")
        action(1,2,ENTRY,OUT,2)
      end
      A.need(File.binread(slot)==bytes && Dir.empty?(box) && C.visited? &&
        W.checkpoint==[*C::COUNTER,8],"Schoolyard roundtrip changed the Centre story/checkpoint")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,A.position[0],1].join(","))
    puts marker
  end
end
