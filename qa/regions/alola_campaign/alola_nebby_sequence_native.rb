# frozen_string_literal: true
require_relative "alola_mahalo_transit_native"
require_relative "alola_nebby_rescue"

# Windows-only action in the neutral Mahalo fixture. The approach and actor
# below do not identify the real scene, enable the bridge or issue its reward.
module AlolaNebbyBattleProbe
  APPROACH = [6028,18,27].freeze
  EVENT_ID = 8
  MARKER = "ALOLA_AL01AM_NATIVE_NEBBY_SEQUENCE_OK"

  def self.need(ok, message)
    raise message unless ok
  end

  module SceneWitness
    def pbStartBattle(battle)
      super
      AlolaNebbyBattleProbe.started(battle)
    end

    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation); pbDisplayMessage(text,true,&animation); end

    def pbFightMenu(index,*)
      slot = @battle.battlers[index].moves.index { |m| m && m.id == :LEAFAGE }
      AlolaNebbyBattleProbe.need(!slot.nil? && (yield slot),"native Spearow move not selected")
      AlolaNebbyBattleProbe.played(@battle)
    end

    def pbEndBattle(result)
      AlolaNebbyBattleProbe.ended(@battle,result)
      super
    end
  end

  module SceneAdapter
    def create_battle_scene
      scene = super
      AlolaNebbyBattleProbe.active? ? scene.extend(SceneWitness) : scene
    end
  end

  def self.active?; @active.equal?(true); end
  def self.position; AlolaIkiTransitProbe.position; end
  def self.healthy_party; $player.party.map { |p| [p,p.hp,p.totalhp] }; end

  # Called only from the pinned scratch copy of Journey.rb. Keep all regular
  # campaign wild scaling, except for this one exact narrative combat.
  def self.keep_fixed_spearow?(battle, args)
    return false unless active? && @actor && position == APPROACH &&
      pbMapInterpreter.get_self.equal?(@actor) && $game_map.events[EVENT_ID].equal?(@actor) &&
      args[4].nil? && args[2].is_a?(Array) && args[2].length == 1 &&
      args[2].first.equal?(@foe) && $game_temp.battle_rules["canLose"].equal?(true)
    need(@fixed_battle.nil?, "authored wild exemption was consumed twice")
    @fixed_battle = battle
    true
  end

  def self.started(battle)
    party = battle.pbParty(1).compact
    need(battle.wildBattle? && !battle.trainerBattle?, "probe got a trainer battle")
    need(!@battle && @fixed_battle.equal?(battle), "native battle did not consume the exact authored wild guard")
    need(position == APPROACH, "native battle started outside the scratch Mahalo approach: #{position.inspect}")
    need(party.size == 1, "native wild opponent count #{party.size}, expected one")
    p = party.first
    # Some Essentials layers clone the Pokemon for battle. The Pokemon entering
    # the battle must carry the exact original individual ID and match the USUM
    # profile below. End-of-battle uses that exact live object, not the seed.
    need(p.equal?(@foe) || p.personalID == @foe.personalID,
      "native individual changed: input #{@foe.species}/#{@foe.level}, battle #{p.species}/#{p.level}")
    @live_foe = p
    profile = [p.species,p.level,p.ability_id,p.moves.map(&:id),p.item_id,p.shiny?]
    gender = {0=>:male,1=>:female}.fetch(p.gender)
    need(@rule.start_spearow(scene:@owner,site:AlolaNebbyRescue::SITE,actor: :SPEAROW,
      battle:battle,foe:p,profile:profile,gender:gender),"native wild roster deviates from USUM: #{profile.inspect}, #{gender}")
    @battle = battle
  end

  def self.played(battle)
    need(@battle.equal?(battle) && @commands < 24,"battle input not owned")
    @commands += 1
  end

  def self.ended(battle,result)
    need(@battle.equal?(battle) && @commands.positive? && result == battle.decision,
      "native ending is not this battle")
    @ended = result
  end

  def self.callback(decision,can_lose)
    return unless active?
    need(can_lose.equal?(true) && decision == @ended && position == APPROACH &&
      @callback.nil?,"wrong native after-battle callback")
    @callback = decision
  end

  def self.interact
    need(position == APPROACH && pbMapInterpreter.get_self.equal?(@actor),
      "rescue interpreter is not the scratch actor")
    return if @rule.stage == :sequence
    begin
      before = healthy_party
      $player.party.each(&:heal)
      need(@rule.accept_lillie_heal(scene:@owner,site:AlolaNebbyRescue::SITE,
        actor: :LILLIE,before:before,after:healthy_party),"same party not healed")
      need(!$DEBUG && !BattleCreationHelperMethods.skip_battle? && $game_temp.battle_rules.empty?,
        "unexpected rules or battle skipped")
      @foe = Pokemon.new(:SPEAROW,4)
      @foe.gender = 1
      @foe.ability = :KEENEYE
      @foe.item = nil
      @foe.shiny = false
      @foe.moves = [:LEER,:PURSUIT].map { |id| Pokemon::Move.new(id) }
      # These are scratch controls, not claims about Run/Poke Balls in USUM.
      begin
        setBattleRule("single","canlose","noexp","nomoney","noanims","outcomevar",-1)
        @active = true
        raw = WildBattle.start_core(@foe)
        need(@rule.battle_result(battle:@battle,foe:@live_foe,callback:@callback,
          returned:raw,defeated:@live_foe && @live_foe.fainted?) && !$game_temp.player_transferring &&
          position == APPROACH,"native victory was not independently confirmed")
      ensure
        @active = false
        $game_temp.clear_battle_rules
      end
    end
  end

  def self.action(scene)
    $game_player.turn_generic(8)
    need($game_player.check_event_trigger_there([0]) && @actor.starting,"native Action did not start")
    deadline = System.uptime + 150
    while @actor.starting || pbMapInterpreter.running?
      Graphics.update
      Input.update
      scene.update
      need(System.uptime < deadline,"Spearow action timed out")
    end
  end

  # Native command and movement witnesses in the neutral approach. No authored
  # bridge, character art, inventory transaction, or Iki story handoff.
  def self.tick_until(scene,message)
    timeout=System.uptime+12
    loop do
      Graphics.update
      Input.update
      scene.update
      need(System.uptime<timeout,message)
      break if yield
    end
  end

  def self.mount_sequence_event(owner,id,x,y,role)
    event=RPG::Event.new(x,y)
    event.id=id
    event.name="Alola QA - Nebby #{role}"
    page=event.pages.fetch(0)
    page.graphic.character_name="AlolaNeutralQASprite"
    page.trigger=0
    page.list=[RPG::EventCommand.new(355,0,["AlolaNebbyBattleProbe.sequence_action"]),
      RPG::EventCommand.new(0,0,[])]
    if role==:BRIDGE
      page.list.unshift(RPG::EventCommand.new(225,0,[@shake_power,5,12]))
    end
    need(!owner.events.key?(id),"sequence would overwrite an actor")
    live=Game_Event.new(owner.map_id,event,owner)
    owner.events[id]=live
    live
  end

  def self.sequence_action
    owner,live,role,signal=@sequence_action
    need(owner.equal?($game_map) && owner.events[live.id].equal?(live) &&
        pbMapInterpreter.running? && pbMapInterpreter.get_self.equal?(live),
        "foreign Nebby scene actor")
    case role
    when :BRIDGE
      need($game_screen.instance_variable_get(:@shake_power)==@shake_power &&
           $game_screen.instance_variable_get(:@shake_duration)>0,
           "native shake was not issued")
    when :PLAYER
      need(position==APPROACH && $game_player.passable?(18,27,6),"cannot reach protective stance")
      $game_player.move_generic(6,true)
      need(position==[6028,19,27],"player never took the protective step")
    when :NEBBY
      need(position==[6028,19,27] && [live.x,live.y]==[20,27],"collapse staging shifted")
      live.move_generic(2)
      need([live.x,live.y]==[20,28],"Nebby collapse witness did not move")
    when :TAPU_KOKO
      need(position==[6028,19,27] && [live.x,live.y]==[22,27],"rescue staging shifted")
      live.move_generic(4)
      need([live.x,live.y]==[21,27],"Tapu Koko witness never approached")
    else
      raise "unknown sequence role"
    end
    need(@rule.observe(scene:@owner,site:AlolaNebbyRescue::SITE,actor:role,signal:signal),
         "native scene actions out of order")
    @performed << signal
  end

  def self.perform_sequence(scene,owner)
    contents=Marshal.dump($bag)
    @performed=[]
    actors={}
    fake=Object.new
    need(!@rule.observe(scene:fake,site:AlolaNebbyRescue::SITE,actor: :BRIDGE,signal: :shake_1) &&
         !@rule.observe(scene:@owner,site:AlolaNebbyRescue::SITE,actor: :TAPU_KOKO,signal: :rescue),
         "wrong context or early rescue was accepted")
    AlolaNebbyRescue::SEQUENCE.each_with_index do |(signal,role),i|
      @shake_power=i+2 if role==:BRIDGE
      x,y={BRIDGE:[16,27],PLAYER:[16,28],NEBBY:[20,27],TAPU_KOKO:[22,27]}.fetch(role)
      live=mount_sequence_event(owner,30+i,x,y,role)
      actors[live.id]=live
      @sequence_action=[owner,live,role,signal]
      live.start
      need(live.starting,"native scene action did not queue")
      tick_until(scene,"native scene action failed to settle") do
        @performed.last==signal && !live.starting && !live.moving? &&
          !$game_player.moving? && !pbMapInterpreter.running? && !$game_temp.player_transferring
      end
    end
    need(@rule.stage==:rescued && @performed==AlolaNebbyRescue::SEQUENCE.map(&:first) &&
         Marshal.dump($bag)==contents,"rescue incomplete or inventory affected")
    need(!@rule.observe(scene:@owner,site:AlolaNebbyRescue::SITE,actor: :TAPU_KOKO,signal: :rescue),
         "rescue could repeat")
    $game_player.move_generic(4,true)
    tick_until(scene,"return from protective stance failed") { position==APPROACH && !$game_player.moving? }
  ensure
    @sequence_action=nil
    actors&.each do |id,live|
      need(owner.events[id].equal?(live),"scene actor ownership changed")
      owner.events.delete(id)
    end
  end

  def self.prove(scene,gate,receipt)
    need(position == APPROACH && $game_map.events.empty? && !File.exist?("Data/Map6029.rxdata"),
      "not an isolated Mahalo approach")
    from = $game_map
    @owner = Object.new
    @rule = AlolaNebbyRescue.new(hau_gate:gate,hau_receipt:receipt,scene:@owner,
      owner:receipt.fetch("owner"),edition:receipt.fetch("edition"))
    need(@rule.stage == :approach,"native first Hau prerequisite absent")
    member = $player.party.first
    need(member && member.hp > 0 && $player.party.one? && member.species == :ROWLET,"starter changed")
    member.hp = 1
    event = RPG::Event.new(18,26)
    event.id = EVENT_ID
    event.name = "Alola QA - batalha isolada, fora da ponte"
    page = event.pages.fetch(0)
    page.graphic.character_name = "AlolaNeutralQASprite"
    page.trigger = 0
    page.list = [RPG::EventCommand.new(355,0,["AlolaNebbyBattleProbe.interact"]),
      RPG::EventCommand.new(0,0,[])]
    @actor = Game_Event.new(from.map_id,event,from)
    from.events[EVENT_ID] = @actor
    @commands = 0
    BattleCreationHelperMethods.singleton_class.prepend(SceneAdapter)
    EventHandlers.add(:on_end_battle,:blue_alola_nebby_spearow_qa,proc { |d,lose| callback(d,lose) })
    action(scene)
    need(@rule.stage == :sequence && @commands.positive? && $player.party.first.equal?(member) &&
      !@rule.stone_delivery(scene:@owner,site:AlolaNebbyRescue::SITE,actor: :LILLIE,
        before:{},after:{SPARKLINGSTONE:1}),"victory did not leave the stone and scene closed")
    moves = @commands
    action(scene)
    need(@commands == moves && @rule.stage == :sequence,"repeated action started a second battle")
    perform_sequence(scene,from)
    phase = ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
    File.binwrite("Data/alola-nebby-sequence-#{phase}.txt",
      [ENV.fetch("BLUE_ALOLA_HOME6027_NONCE"),MARKER,1,4,"KEENEYE","LEER","PURSUIT",6,3,0,0].join(","))
  ensure
    EventHandlers.remove(:on_end_battle,:blue_alola_nebby_spearow_qa)
    if from && @actor
      need(from.events[EVENT_ID].equal?(@actor),"Spearow scratch actor displaced")
      from.events.delete(EVENT_ID)
    end
  end

  module MahaloWitness
    def roundtrip!(scene,gate,receipt,battle_starter)
      @blue_nebby_case = [gate,receipt]
      super
    ensure
      @blue_nebby_case = nil
    end

    def step(direction,dest,scene)
      result = super
      if @blue_nebby_case && dest == AlolaNebbyBattleProbe::APPROACH
        AlolaNebbyBattleProbe.prove(scene,*@blue_nebby_case)
      end
      result
    end
  end
end

AlolaIkiTransitProbe.singleton_class.prepend(AlolaNebbyBattleProbe::MahaloWitness)
