# Join the existing physical Verdant proof to the real Recon fight without
# changing Game.exe process or moving the starter out of its owned slot.
module AlolaRoute03MeadowNative
  module Witness; end
  def self.need(ok,message)
    raise message unless ok
  end
end
require_relative "alola_seaward_recon_contact_native"
require_relative "alola_seaward_recon_battle_native"

module AlolaVerdantSeawardQA
  MARK="ALOLA_AL01BP_NATIVE_VERDANT_RECON_MEADOW_RETURN_OK"
  ENTRY=[6036,40,14].freeze
  MEADOW=[6036,1,16].freeze
  CAVE=[6037,25,1].freeze
  STAND=[6037,11,16].freeze
  ID=990
  CALLBACK=:blue_alola_verdant_recon_qa
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  Receipt=Struct.new(:verdant,:edition,:challenger,:starter)
  ROSTERS={"ULTRA_SUN"=>"Dulse","ULTRA_MOON"=>"Soliera"}.freeze

  def self.v; AlolaVerdantDenProbe; end
  def self.need(ok,msg); v.need(ok,"Verdant/Recon: #{msg}"); end

  def self.route_meadow(scene,goal)
    target=goal[1,2]
    steps=0
    until v.position==goal
      map,x,y=v.position
      need(map==6036 && steps<60,"Meadow leg left its intended area")
      d=@itinerary.fetch([x,y,*target].join(","))
      dx,dy=DIR.fetch(d)
      v.door_step(d,[map,x+dx,y+dy],scene)
      steps+=1
    end
    steps
  end

  def self.cave_walk(scene,label)
    lines=File.readlines("Data/alola-verdant-seaward-#{label}.csv",chomp:true)
    need(lines.length==29,"wrong cave route")
    lines.each do |line|
      row=line.split(",").map { |n| Integer(n,10) }
      d,x,y=row
      dx,dy=DIR.fetch(d)
      map,cx,cy=v.position
      need(row.length==3 && map==6037 && [cx+dx,cy+dy]==[x,y],"non-local cave movement")
      v.door_step(d,[6037,x,y],scene)
    end
    lines.length
  end

  def self.recon_press(scene,actor)
    need(v.position==STAND && v.quiet? && !$game_player.passable?(11,16,8),
      "not at the exact native Recon contact")
    $game_player.turn_up
    need($game_player.check_event_trigger_there([0]) && actor.starting,
      "native Action did not launch the staged challenger")
    deadline=System.uptime+85
    stable=0
    while stable<3
      Graphics.update
      Input.update
      scene.update
      stable=(v.position==STAND && v.quiet?) ? stable+1 : 0
      need(System.uptime<deadline || stable==3,"Recon Action did not return")
    end
  end

  def self.recon_heard
    actor=@live
    need(actor && $game_map.events[ID].equal?(actor) && pbMapInterpreter.running? &&
      pbMapInterpreter.get_self.equal?(actor) && v.position==STAND,"foreign native challenger")
    if @results==[2,1]
      @rejects+=1
      return
    end
    goal=@results.empty? ? 2 : 1
    prior_mode=$PokemonGlobal.blue_story_mode
    prior_party=$player.party.dup
    $PokemonGlobal.blue_story_mode=:battle
    ally=Pokemon.new(goal==2 ? :ROWLET : :SWAMPERT,goal==2 ? 1 : 70)
    ally.moves=[Pokemon::Move.new(goal==2 ? :SPLASH : :AURASPHERE)]
    $player.party.replace([ally])
    begin
      v.trace("Recon native duel starts #{@name} target=#{goal}")
      outcome=AlolaReconBattleQA.run_observed(AlolaReconBattleQA::Duel.new(@name,goal))
      need(outcome==goal && !ally.fainted? && v.position==STAND &&
        !$game_temp.player_transferring,"wrong real battle or blackout")
      @results << outcome
      v.trace("Recon native duel finished #{@name} result=#{outcome}")
    ensure
      $player.party.replace(prior_party)
      $PokemonGlobal.blue_story_mode=prior_mode
    end
  end

  def self.prove(scene,edition,nonce,saves,verdant,starter)
    need(verdant && v.position==ENTRY && $player.party.first.equal?(starter) &&
      $bag.quantity(:NORMALIUMZ)==1 && Dir.empty?(saves),"same session's Verdant result missing")
    @itinerary={}
    File.readlines("Data/alola-verdant-meadow-controls.txt",chomp:true).each do |line|
      m=/\A([0-9]+,[0-9]+,[0-9]+,[0-9]+)=([2468])\z/.match(line)
      need(m && !@itinerary.key?(m[1]),"invalid Meadow direction")
      @itinerary[m[1]]=Integer(m[2],10)
    end
    bag=Marshal.dump($bag)
    vars=Marshal.dump([$game_switches,$game_self_switches,$player.badges,$player.money])
    meadow_steps=route_meadow(scene,MEADOW)
    v.door_step(4,MEADOW,scene,false)
    v.cross(MEADOW,[0,16],4,CAVE,2,scene)
    cave_steps=cave_walk(scene,"out")
    need(v.position==STAND && $game_map.events.empty?,"wrong authored Recon pocket")
    event=RPG::Event.new(11,15)
    event.id=ID
    @name=ROSTERS.fetch(edition)
    event.name=@name
    page=event.pages.fetch(0)
    page.graphic.character_name="AlolaNeutralReconQA"
    page.trigger=0
    page.through=false
    page.list=[RPG::EventCommand.new(355,0,["AlolaVerdantSeawardQA.recon_heard"]),
               RPG::EventCommand.new(0,0,[])]
    owner=$game_map
    actor=Game_Event.new(6037,event,owner)
    owner.events[ID]=@live=actor
    @results=[]
    @rejects=0
    dex=safeAccessDexNav
    sand=GameData::Move.get(:SANDATTACK)
    need(dex.is_a?(DexNavMapData) && !dex.is_active? && sand.function_code=="LowerTargetAccuracy1" &&
      sand.category==2 && sand.power==0,"stock DexNav or compiled Recon move differs")
    BattleCreationHelperMethods.singleton_class.prepend(AlolaReconBattleQA::Selector)
    EventHandlers.add(:on_end_battle,CALLBACK,proc { |d,lose| AlolaReconBattleQA.duel&.callback(d,lose) })
    begin
      3.times { recon_press(scene,actor) }
      need(@results==[2,1] && @rejects==1,"defeat, retry or repeat guard differs")
    ensure
      EventHandlers.remove(:on_end_battle,CALLBACK)
      need(owner.events.delete(ID).equal?(actor),"challenger identity changed")
      @live=nil
    end
    cave_steps+=cave_walk(scene,"back")
    v.door_step(8,CAVE,scene,false)
    v.cross(CAVE,[25,0],8,MEADOW,6,scene)
    @return_receipt=Receipt.new(verdant,edition,@name,starter).freeze
    joined=AlolaVerdantHalaJoinedQA::Witness.new(scene,@return_receipt,verdant,starter)
    joined.reunion
    meadow_steps+=route_meadow(scene,ENTRY)
    v.door_step(6,ENTRY,scene,false)
    need(meadow_steps==82 && cave_steps==58 && v.position==ENTRY &&
      $player.party.first.equal?(starter) && Marshal.dump($bag)==bag &&
      vars==Marshal.dump([$game_switches,$game_self_switches,$player.badges,$player.money]) &&
      Dir.empty?(saves),"physical return, starter, crystals or saves changed")
    File.binwrite("Data/alola-verdant-recon-#{edition.downcase}.txt",
      [nonce,MARK,edition,@name,*@results,meadow_steps,cave_steps,2,3,*v.position,0].join(","))
    joined.grand_trial(nonce,saves)
    joined
  end
end
require_relative "alola_verdant_hala_joined_native"
