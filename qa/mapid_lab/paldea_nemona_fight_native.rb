# Windows scratch observer; core battle engine owns every attack and outcome.
load "Data/paldea_nemona_motion_native.rb"
require_relative "paldea_nemona_fight_native_copied_adapters"
require_relative "paldea_nemona_fight_native_payout_witness"

module PaldeaNemonaFightNative
  MARKER="MAPID_PALDEA_A04N_NEMONA_NATIVE_REAL_WIN_LOSS_TERA_GATE_CLOSED_OK"
  TYPE=:PALDEAN_SV_NEMONA
  ENGINE=PaldeaNemonaMotionNative
  OWNER=PaldeaA04nNemonaExactOwner
  PAYOUT=PaldeaA04nPayoutWitness
  attr_reader :armed

  def self.need(v,why)
    raise "Nemona native QA: #{why}" unless v
  end

  def self.xy(o); [o.x,o.y]; end
  def self.active?; @active==true; end
  def self.case; @case; end
  def self.track; @track; end
  def self.snapshot(p)
    [p.species.to_s,p.level,p.ability_id.to_s,p.moves.map { |m| m.id.to_s },p.gender,p.item_id]
  end

  module NativeCommands
    def pbStartBattle(battle)
      super
      cfg=PaldeaNemonaFightNative.case
      wants=cfg[5].map { |species,level,ability,moves,tera| [species,level,ability,moves,0,nil] }
      trainers=Array(battle.opponent)
      trainer=trainers.first
      foes=battle.pbParty(1).compact
      party=battle.pbParty(0).compact
      check=PaldeaNemonaFightNative
      plain=foes.map { |p| check.snapshot(p) }
      source=check.track.fetch(:built_foes)
      flags={campaign:defined?(BlueCampaign) && BlueCampaign.active?,
             story_cap:defined?(BlueStory) && BlueStory.enabled? && battle.instance_variable_get(:@blue_story_cap)}
      check.need(trainers.length==1 && trainer && trainer.name=="Nemona" &&
        trainer.trainer_type==PaldeaNemonaFightNative::TYPE,
        "wrong actual opponent identity: #{trainers.map { |x| [x&.name,x&.trainer_type] }.inspect}")
      check.need(party.length==1 && party[0].species.to_s==cfg[1] &&
        party[0].level==cfg[2] && party[0].hp>0,
        "wrong actual starter: #{party.map { |p| check.snapshot(p) }.inspect}")
      check.need(source==wants,"wrong official roster before Battle initializer: #{source.inspect} wanted #{wants.inspect}")
      check.need(plain==wants,
        "Battle initializer changed authored roster: #{source.inspect} -> #{plain.inspect}; modifiers #{flags.inspect}")
      check.need(foes.all? { |p| p.hp>0 } && battle.decision==0 && battle.canLose,
        "HP, decision, or canLose before first command: #{[foes.map(&:hp),battle.decision,battle.canLose].inspect}")
      check.need(foes.last.tera_type==:ELECTRIC && !foes.first.terastal_able?,
        "Tera restrictions differ: #{foes.map { |p| [p.species,p.tera_type,p.terastal_able?] }.inspect}")
      check.need(battle.moneyGain && battle.internalBattle && battle.expGain,
        "actual Journey preparation differs: #{[battle.moneyGain,battle.internalBattle,battle.expGain,flags].inspect}")
      # Journey's real Preparation enables all three after core noExp/noMoney.
      # Only this exact disposable battle reasserts the QA noExp declaration.
      # The moneyGain flag and its genuine payout are deliberately untouched.
      battle.expGain=false
      check.need(!battle.expGain,"exact QA noExp could not be restored on its own battle")
      battle.extend(PaldeaNemonaFightNative::PAYOUT::Observer)
      PaldeaNemonaFightNative.track[:starts]+=1
    end

    def pbCommandMenu(*); 0; end
    def pbDisplayConfirmMessage(*); false; end
    def pbDisplayPausedMessage(text,&animation)
      pbDisplayMessage(text,true,&animation)
    end

    def pbFightMenu(index,*)
      battler=@battle.battlers.fetch(index)
      k=PaldeaNemonaFightNative.case[3].to_sym
      move=battler.moves.index { |m| m && m.id==k && m.pp>0 }
      trace=PaldeaNemonaFightNative.track
      trace[:pawmi_seen] ||= @battle.battlers.any? { |b| b && b.index.odd? && b.species==:PAWMI }
      PaldeaNemonaFightNative.need(move && trace[:commands]<35 && (yield move),
          "native move menu rejected the genuine #{k} choice or timed out")
      trace[:commands]+=1
    end

    def pbEndBattle(result)
      t=PaldeaNemonaFightNative.track
      t[:raw_scene_decisions] << [result,@battle.decision]
      t[:foe_hp]=@battle.pbParty(1).compact.map(&:hp)
      t[:hero_hp]=@battle.pbParty(0).compact.map(&:hp)
      super
    end
  end

  module NativeScene
    def create_battle_scene
      result=super
      if PaldeaNemonaFightNative.active?
        PaldeaNemonaFightNative.need(result.is_a?(Battle::Scene) &&
             result.respond_to?(:pbForceEndSpeech,true),"real graphical DBK scene unavailable")
        result.extend(NativeCommands)
      end
      return result
    end
  end

  module RivalTeraPolicy
    def pbRegisterEnemySpecialAction(idx)
      result=super
      if PaldeaNemonaFightNative.active?
        p=@battle.battlers[idx]
        if p && idx.odd? && p.species==:PAWMI
          PaldeaNemonaFightNative.track[:pawmi_seen]=true
          if @battle.pbCanTerastallize?(idx) && !@battle.pbRegisteredTerastallize?(idx)
            @battle.pbRegisterTerastallize(idx) # canonical first opportunity; no result modification
          end
        elsif p && idx.odd?
          # Stock may expose a latent type even on a Pokemon authored NoTera.
          # Keep the exact Nemona lead out of the Tera action queue, not out of the battle.
          PaldeaNemonaFightNative.need(!p.pokemon.terastal_able?,"authored lead leaked Tera eligibility")
          @battle.pbUnregisterTerastallize(idx) if @battle.pbRegisteredTerastallize?(idx)
          PaldeaNemonaFightNative.need(!@battle.pbRegisteredTerastallize?(idx),
                                        "authored non-Tera lead would take the Tera action")
        end
      end
      result
    end
  end

  module TeraWitness
    def pbTerastallize(idx)
      b=@battlers[idx]
      ready=PaldeaNemonaFightNative.active? && b && !b.tera?
      ans=super
      if ready && b.tera?
        PaldeaNemonaFightNative.need(idx.odd? && b.species==:PAWMI && b.tera_type==:ELECTRIC,
               "wrong entity or type Terastallized in actual engine")
        PaldeaNemonaFightNative.track[:tera] << [b.species,b.tera_type]
      end
      ans
    end
  end

  def self.prepare_trainer(cfg)
    party=cfg[5].map do |name,level,ability,moves,tera|
      species=GameData::Species.get(name.to_sym)
      need(species.abilities.first==ability.to_sym,"compiled official roster slot differs")
      {species:name.to_sym,level:level,ability:ability.to_sym,ability_index:0,
       moves:moves.map(&:to_sym),gender:0,no_tera:tera.nil?,tera_type:tera&.to_sym}
    end
    # Immutable trainer-table data is not registered or written to disk.
    orb=GameData::Item.get(:TERAORB)
    need(orb.has_flag?("TeraOrb") && !$bag.has?(:TERAORB),"Tera Orb only belongs to the opponent")
    s=GameData::Trainer.new({id:[TYPE,"Nemona",0],trainer_type:TYPE,real_name:"Nemona",
         version:0,items:[:TERAORB],pokemon:party})
    s.to_trainer
  end

  def self.on_touch_battle
    need(@armed && !active? && @track[:invoked]==0 &&
         $game_map.map_id==8012 && xy($game_player)==[28,2] &&
         xy($game_map.events.fetch(1))==[28,3] && $game_map.events.fetch(1).direction==8 &&
         $game_player.direction==2 && pbMapInterpreter.instance_variable_get(:@event_id)==2,
         "battle did not follow exact real touch and approach")
    @armed=false
    @track[:invoked]+=1
    trainer=prepare_trainer(@case)
    @track[:built_foes]=trainer.party.map { |p| snapshot(p) }
    need(!BattleCreationHelperMethods.skip_battle?,"native battle would skip")
    before_wallet=[$player.money,$stats.battle_money_gained,$stats.battle_money_lost]
    before_bag=Marshal.dump($bag)
    before_variable_one=$game_variables[1]
    before_party=$player.party.map { |p| [p.object_id,p.species,p.level,p.exp,p.item_id] }
    interpreter=pbMapInterpreter
    attempt=OWNER::Attempt.new(marker: :a04n_detached_only,starter:@case[1].to_sym,
                                event:$game_map.events.fetch(2),used:false)
    event=attempt.event
    actor=$game_map.events.fetch(OWNER::ACTOR)
    unless OWNER.owner?($game_map,$game_player,interpreter,event)
      params=event.list.map do |c|
        [c.code,c.parameters.map do |p|
          p.respond_to?(:list) && p.respond_to?(:repeat) ?
            [p.class.to_s,p.repeat,p.skippable,p.list.map { |m| [m.code,m.parameters] }] : p
        end]
      end
      need(false,"exact event owner refused #{$game_map.map_id},#{event.id},#{event.trigger}: " +
        "#{[interpreter.running?,interpreter.get_self.equal?(event),event.equal?($game_map.events.fetch(event.id))].inspect}, " +
        "#{[xy(event),xy(actor),actor.direction,actor.character_name,actor.id,
             xy($game_player),$game_player.direction,params].inspect}")
    end
    unless OWNER.unchanged_roster?(trainer,attempt.starter)
      need(false,"exact prebattle roster refused: #{[trainer.name,trainer.trainer_type,trainer.version,trainer.items,
        attempt.starter,trainer.party.map { |p| [snapshot(p),p.hp,p.terastal_able?,p.tera_type] }].inspect}")
    end
    setBattleRule("single")
    setBattleRule("canLose")
    setBattleRule("cannotRun")
    setBattleRule("noPartner")
    setBattleRule("noExp")
    setBattleRule("noMoney")
    setBattleRule("outcomeVar",0) # do not reuse the existing campaign result variable
    @active=true
    previous_pos=xy($game_player)
    result=nil
    witnessed=OWNER.with_attempt(map:$game_map,hero:$game_player,interpreter:interpreter,
                                 attempt:attempt,trainer:trainer) do
      PAYOUT.measure(player:$player,stats:$stats,attempt:attempt) { result=TrainerBattle.start_core(trainer) }
    end
    need(witnessed.is_a?(Array) && witnessed[0]==result && attempt.used,"missing one owned RAM-only native payout")
    @track[:payout]=witnessed[2]
    @active=false
    ENGINE.closed_scene
    need(xy($game_player)==previous_pos && before_wallet==[$player.money,$stats.battle_money_gained,$stats.battle_money_lost] &&
         $game_variables[1]==before_variable_one && before_bag==Marshal.dump($bag) && before_party==$player.party.map { |p| [p.object_id,p.species,p.level,p.exp,p.item_id] } &&
         $player.able_pokemon_count==1 && result==@case[4] &&
         @track[:commands]>0 && @track[:starts]==1 && @track[:ended]==[[result,true]] &&
         @track[:raw_scene_decisions]==[[result,result]],
         "rewritten result, unexpected blackout or no true outcome")
    if result==1
      need(@track[:foe_hp].length==2 && @track[:foe_hp].all? { |hp| hp==0 } && @track[:pawmi_seen],
           "victory did not defeat both real foes")
    elsif result==2
      need(@track[:hero_hp]==[0],"lost without the genuine player KO")
    end
    need(@track[:tera]==(@track[:pawmi_seen] ? [[:PAWMI,:ELECTRIC]] : []),
         "Pawmi was present but did not use the authentic Electric Tera once")
    @track[:result]=result
  ensure
    @active=false
  end

  def self.wait_field(interpreter)
    deadline=System.uptime+150
    actor=$game_map.events.fetch(1)
    loop do
      interpreter.update
      Graphics.update
      Input.update
      $game_player.update
      $scene.updateMaps
      $scene.updateSpritesets
      ENGINE.closed_scene
      need(System.uptime<deadline,"native field/battle interpreter exceeded its bound")
      break if !interpreter.running? && !actor.move_route_forcing && !$game_player.move_route_forcing
    end
  end

  def self.run
    nonce=ENV.fetch("BLUE_PALDEA_A04N_NEMONA_FIGHT_NONCE")
    label=ENV.fetch("BLUE_PALDEA_A04N_NEMONA_FIGHT_CASE")
    road_mode=ENV.fetch("BLUE_PALDEA_A04O_WALK","0")=="1"
    combo_mode=ENV.fetch("BLUE_PALDEA_A04R_WITH_NURSE","0")=="1"
    gate_mode=ENV.fetch("BLUE_PALDEA_A04Z_SOUTH_GATE","0")=="1"
    academy_mode=ENV.fetch("BLUE_PALDEA_A04AB_ACADEMY","0")=="1"
    respawn_mode=ENV.fetch("BLUE_PALDEA_A04AC_RESPAWN","0")=="1"
    need((!combo_mode || road_mode) && (!gate_mode || !(road_mode || combo_mode)) &&
         (!academy_mode || gate_mode) && (!respawn_mode || (road_mode && combo_mode && !gate_mode && !academy_mode)),
         "separate controlled route fixtures")
    load "Data/paldea_a04z_mesagoza_south_native.rb" if gate_mode
    load "Data/paldea_a04ab_academy_native.rb" if academy_mode
    if road_mode
      load "Data/paldea_a04o_nemona_los_platos_native.rb"
      road=PaldeaA04oNativeRoad.sealed_input
      need(label=="fuecoco_win","combined road is one exact representative branch")
    end
    profile=File.realpath(ENV.fetch("BLUE_PALDEA_A04N_NEMONA_FIGHT_PROFILE"))
    saves=File.realpath(File.join(profile,"saves"))
    need(nonce.match?(/\A[0-9a-f]{24}\z/) && File.dirname(saves).casecmp?(profile) &&
         Dir.empty?(saves),"wrong disposable no-save battle profile")
    SaveData.send(:remove_const,:SAVE_DIR)
    SaveData.const_set(:SAVE_DIR,saves.freeze)
    plan,cases=load_data("Data/blue-paldea-nemona-fight-native-route.dat")
    index=load_data("Data/MapInfos.rxdata")
    @case=cases.find { |row| row[0]==label }
    blocked=[8000,8013,8014,8028,8029]
    blocked<<8031 unless academy_mode
    blocked<<8002 unless gate_mode
    need(@case && plan==ENGINE::EXPECTED && index.fetch(8012).name=="South Province (Area One)" &&
         blocked.none? { |id| index.key?(id) } &&
         (!academy_mode || index.fetch(8031).name=="Academy Entrance Hall") &&
         (!gate_mode || (PaldeaA04zSouthGate::EXPECTED[label]==@case[4] && index.fetch(8002).name=="Mesagoza")) &&
         (road_mode ? index.fetch(8001).name=="Los Platos" : !index.key?(8001)),
         "missing exact case or unrelated map")
    start,cap,mark,actor_route=plan
    SaveData.initialize_bootup_values
    Game.start_new
    # Native selection in disposable setup only; nothing changes this during either battle.
    BlueStory.choose_mode(:story) unless BlueCampaign.active?
    need(BlueCampaign.active? && BlueStory.stage==0 && $player.badge_count==0,
         "exact fresh Journey wallet assumptions missing")
    $DEBUG=false
    $game_system.encounter_disabled=true
    $PokemonGlobal.surfing=false
    $PokemonGlobal.diving=false
    pbUpdateVehicle
    if road_mode
      $map_factory.setup(8001)
      $game_player.moveto(27,11)
    else
      $map_factory.setup(8012)
      $game_player.moveto(*start)
    end
    starter=Pokemon.new(@case[1].to_sym,@case[2],$player)
    starter.learn_move(@case[3].to_sym)
    $player.party.replace([starter])
    original_party_ids=$player.party.map(&:object_id)
    need(starter.moves.any? { |m| m.id==@case[3].to_sym && m.pp>0 } && $player.able_pokemon_count==1,
         "current starter cannot perform scenario move")
    @armed=true
    @track={starts:0,invoked:0,commands:0,tera:[],pawmi_seen:false,ended:[],raw_scene_decisions:[]}
    BattleCreationHelperMethods.singleton_class.prepend(NativeScene)
    Battle::AI.prepend(RivalTeraPolicy)
    Battle.prepend(TeraWitness)
    EventHandlers.add(:on_end_battle,:paldea_nemona_qa_canonical,
      proc { |outcome,canlose| @track[:ended] << [outcome,canlose] if active? })
    old_scene=$scene
    $scene=Scene_Map.new
    $scene.send(:createSpritesets)
    Graphics.transition(0)
    approach_count=PaldeaA04oNativeRoad.before_battle(profile,road) if road_mode
    if gate_mode
      PaldeaA04zSouthGate.probe_closed(profile,"A04z cold cap before Nemona")
    else
      ENGINE.step(8,start,false)
    end
    actor=$game_map.events.fetch(1)
    tile=$game_map.events.fetch(2)
    need(xy(actor)==actor_route.first && actor.character_name=="NPC_SV_Nemona" &&
         !tile.starting && !$game_self_switches[[8012,2,"A"]],"not a clean exact actor verification")
    ENGINE.step(2,mark,true)
    need(tile.starting && !actor.starting,"did not start from normal player touch")
    interp=pbMapInterpreter
    interp.setup_starting_event
    need(interp.running? && interp.instance_variable_get(:@event_id)==2,"wrong live touch handler")
    PaldeaA04nCopiedAdapters.bind_native_scratch_only { wait_field(interp) }
    need(@track[:result]==@case[4] && @track[:invoked]==1 && $game_self_switches[[8012,2,"A"]] &&
        !tile.starting && xy(actor)==actor_route.last,"did not complete one self-contained native scene")
    ENGINE.step(8,start,true)
    if gate_mode
      PaldeaA04zSouthGate.probe_closed(profile,"A04z cap still closed before binding real result")
    else
      ENGINE.step(8,start,false)
    end
    ENGINE.step(2,mark,true)
    $scene.updateMaps
    need(!tile.starting && !pbMapInterpreter.running? && @track[:invoked]==1 &&
         @track[:starts]==1 && !@armed && Dir.empty?(saves),"revisit re-triggered battle or wrote a save")
    if road_mode
      PaldeaA04oNativeRoad.after_battle(profile,road,approach_count,nonce)
      if combo_mode
        load "Data/paldea_a04p_los_platos_center_native.rb"
        PaldeaLosPlatosCenterNative.check_returned_fuecoco(profile,nonce,original_party_ids)
        if respawn_mode
          load "Data/paldea_a04ac_los_platos_respawn_native.rb"
          PaldeaA04acLosPlatosRespawn.prove(profile,nonce,road,original_party_ids)
        end
      end
      need(Dir.empty?(saves),"roundtrip created a save")
    else
      ENGINE.step(8,start,true)
      PaldeaA04zSouthGate.prove(profile,nonce,label,@track,original_party_ids) if gate_mode
    end
    tera=@track[:tera].empty? ? "PAWMI_NOT_SENT" : "PAWMI_ELECTRIC"
    File.binwrite(File.join(profile,"result-#{label}.txt"),
       [nonce,MARKER,label,@track[:result],@track[:commands],tera,"revisit_once","cap_held_twice",@track[:payout],"wallet_restored"].join("\n")+"\n")
    puts "#{MARKER} #{label} result=#{@track[:result]} commands=#{@track[:commands]} #{tera} volatile_payout=#{@track[:payout]}"
  ensure
    @active=false
    @armed=false
    $scene.send(:disposeSpritesets) if $scene && $scene.respond_to?(:disposeSpritesets,true)
    $scene=old_scene if defined?(old_scene)
  end
end
