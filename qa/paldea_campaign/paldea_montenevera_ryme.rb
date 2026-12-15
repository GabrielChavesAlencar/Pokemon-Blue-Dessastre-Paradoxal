# Montenevera: register, pass three live double battles, then face Ryme.
# Retail scene reference: https://www.youtube.com/watch?v=UwMXCYlkb4o&t=703s.
module PaldeaMontenevera
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  B=PaldeaGymBattleKit
  MID=8011
  KEY="paldea.montenevera.gym.v1"
  GIFT="paldea.montenevera.shadow_ball.v1"
  MACHINE=:PALDEA_TM114_SHADOW_BALL
  LABELS={door:"Montenevera gym door",exit:"Return to Montenevera stage",
    reception:"Montenevera gym reception",start:"MC Sledge stage welcome",stage_return:"Leave Montenevera court",
    tas:"Tas warm-up",lani:"Lani warm-up",sledge:"MC Sledge warm-up",ryme:"Ryme at the stage"}.freeze
  STEPS={tas:2,lani:3,sledge:4,ryme:5}.freeze
  FOE={
    tas:["Tas",5600,[[:SHUPPET,40,nil,nil,0,nil],[:GREAVARD,40,nil,nil,1,nil]]],
    lani:["Lani",5600,[[:HAUNTER,40,nil,nil,1,nil],[:MISDREAVUS,40,nil,nil,1,nil]]],
    sledge:["MC Sledge",5600,[[:SABLEYE,40,nil,nil,0,nil],[:DRIFBLIM,40,nil,nil,0,nil]]],
    ryme:["Ryme",7560,[
      [:BANETTE,41,:INSOMNIA,[:ICYWIND,:SUCKERPUNCH,:SHADOWSNEAK],0,nil],
      [:MIMIKYU,41,:DISGUISE,[:LIGHTSCREEN,:SHADOWSNEAK,:SLASH],0,nil],
      [:HOUNDSTONE,41,:SANDRUSH,[:PLAYROUGH,:CRUNCH,:PHANTOMFORCE],0,nil],
      [:TOXTRICITY,42,:PUNKROCK,[:DISCHARGE,:HEX,:HYPERVOICE],0,:GHOST],
    ]],
  }.transform_values { |name,pay,team| [name,pay,team.map { |species,lvl,a,m,g,t| [species,lvl,a,m&.freeze,g,t].freeze }.freeze].freeze }.freeze

  def self.stage(world)
    n=A.current_state(world).fetch(KEY,0)
    raise ArgumentError,"Invalid Montenevera gym progress" unless (0..6).cover?(n) && n.is_a?(Integer)
    n
  end

  def self.badge?(world)
    H.briefed?(world) && stage(world)==6
  end

  def self.owned?(map,event,id,key)
    map && map.map_id==MID && LABELS.key?(key) &&
      F.owner?(map,event,id,"Paldea: #{LABELS.fetch(key)} [QA]")
  end

  def self.run(world:,map:,event:,id:,key:,player:,able:,fight:,heal:)
    return :wrong_owner unless owned?(map,event,id,key)
    return :briefing_required unless H.briefed?(world)
    n=stage(world)
    rows=A.current_state(world)
    new_stage=nil
    case key
    when :reception then new_stage=1 if n==0
    when :start then new_stage=2 if n==1
    else
      return :wrong_phase unless STEPS.key?(key) && STEPS.fetch(key)==n
      return :need_two if able.call<2
      return :busy if @working
      begin
        @working=true
        name,pay,team=FOE.fetch(key)
        result=fight.call(key,name,team)
        return :unfinished unless A.current_state(world)==rows
        if result==2
          heal.call
          return :lost_retry
        end
        return :unfinished unless result==1
        cash=player.money
        begin
          player.money=cash+pay
          world.instance_variable_set(A::STORE,rows.merge(KEY=>n+1).freeze)
        rescue StandardError
          player.money=cash
          return :payout_failed
        end
        heal.call if key!=:ryme
        return :won
      ensure
        @working=false
      end
    end
    return :wrong_phase unless new_stage
    world.instance_variable_set(A::STORE,rows.merge(KEY=>new_stage).freeze)
    new_stage==1 ? :registered : :ready
  end

  def self.reward(world,bag,register)
    return :no_badge unless badge?(world)
    rows=A.current_state(world)
    return :already_claimed if rows[GIFT]
    return :machine_unavailable unless register.call
    return :no_space unless bag.can_add?(MACHINE,1)
    pockets=bag.pockets
    before=Marshal.load(Marshal.dump(pockets))
    n=bag.quantity(MACHINE)
    begin
      unless bag.add_all(MACHINE,1) && bag.quantity(MACHINE)==n+1
        pockets.replace(before)
        return :no_space
      end
      world.instance_variable_set(A::STORE,rows.merge(GIFT=>true).freeze)
    rescue StandardError
      pockets.replace(before)
      return :no_space
    end
    :granted
  end

  module Crowd
    def pbFaint(*args, &block)
      fainted=respond_to?(:pokemon) && pokemon
      result=super
      PaldeaMontenevera.cheer(@battle,self,fainted)
      result
    end
  end

  def self.with_crowd(trainer)
    old=@cheering
    @cheering=[trainer.party.dup,{}.compare_by_identity]
    yield
  ensure
    @cheering=old
  end

  def self.cheer(battle,battler,fallen)
    session=@cheering
    return unless session && battle && fallen && battler.fainted? &&
      battle.respond_to?(:pbParty) && battle.respond_to?(:battlers)
    opponents,seen=session
    return if seen[fallen] || !battle.pbParty(1).compact.any? { |p| opponents.any? { |owned| owned.equal?(p) } }
    seen[fallen]=true
    victors=battle.battlers.compact.select { |member| member.index.odd?!=battler.index.odd? && !member.fainted? }
    return if victors.empty?
    # Local 2D adaptation of the original crowd cheering after a knockout.
    stat=[:ATTACK,:DEFENSE,:ACCURACY][(seen.length-1)%3]
    raised=victors.select { |member| member.respond_to?(:pbCanRaiseStatStage?) &&
      member.pbCanRaiseStatStage?(stat,member,nil,false) }
    return if raised.empty?
    battle.pbDisplay("A torcida vibrou com a jogada!")
    raised.each { |member| member.pbRaiseStatStage(stat,1,member) }
  end

  def self.native(key,name,team)
    type=key==:ryme ? :PALDEA_QA_RYME : :PALDEA_QA_MONTENEVERA_TRAINER
    return nil unless B.register(type,type.to_s,key==:ryme ? "Líder de Ginásio" : "Treinador de Ginásio",key==:ryme ? 1 : 0)
    style=nil
    if key==:ryme
      return nil unless Battle::Battler.method_defined?(:pbFaint) &&
        Battle::Battler.method_defined?(:pbCanRaiseStatStage?) && Battle::Battler.method_defined?(:pbRaiseStatStage)
      Battle::Battler.prepend(Crowd) unless Battle::Battler.ancestors.include?(Crowd)
      style=method(:with_crowd)
    end
    B.battle(type,name,team,format: :double,style:style)
  end

  def self.at?(id,event,key,x,y)
    owned?($game_map,event,id,key) && [$game_player.x,$game_player.y]==[x,y] &&
      PaldeaLevinciaStream.adjacent?($game_player,event)
  end

  def self.door?(id,event,key,x,y)
    return false unless at?(id,event,key,x,y) && H.briefed?($PokemonGlobal)
    return stage($PokemonGlobal)>=2 if key==:stage_return
    [:door,:exit].include?(key)
  end

  def self.start?(id,event,x,y)
    return false unless at?(id,event,:start,x,y) && H.briefed?($PokemonGlobal)
    action(id,event,:start,x,y) if stage($PokemonGlobal)==1
    return true if stage($PokemonGlobal)>=2
    pbMessage("Registre-se primeiro na recepção do ginásio.")
    false
  end

  def self.prepare_tm
    B.machine(MACHINE,"PaldeaMonteneveraShadow Ball","MT114",:SHADOWBALL)
  end

  def self.action(id,event,key,x,y)
    return unless at?(id,event,key,x,y)
    world=$PokemonGlobal
    before=badge?(world)
    response=run(world:world,map:$game_map,event:event,id:id,key:key,player:$player,
        able:-> { $player.party.count(&:able?) },fight:method(:native),heal:-> { $player.heal_party })
    texts={registered:"Desafio de Montenevera: fale com MC Sledge no palco. Traga dois Pokémon aptos a lutar.",
           ready:"MC Sledge: Tas, Lani e eu vamos aquecer a torcida, nessa ordem.",
           need_two:"Você precisa de dois Pokémon aptos para a batalha em dupla.",
           lost_retry:"Recupere a equipe e tente novamente a partir desta batalha."}
    pbMessage(texts[response]) if texts.key?(response)
    if key==:ryme && badge?(world)
      pbMessage("Ryme: A Insígnia Fantasma é sua!") unless before
      state=reward(world,$bag,method(:prepare_tm))
      pbMessage("Recebeu a MT114, Shadow Ball.") if state==:granted
      pbMessage("Volte quando houver espaço na Bolsa para a MT114.") if state==:no_space
    end
    response
  end
end

if defined?(EventHandlers)
  EventHandlers.add(:on_enter_map,:paldea_montenevera_tm,proc { |_prior|
    world=$PokemonGlobal
    PaldeaMontenevera.prepare_tm if world && PaldeaMontenevera::A.current_state(world)[PaldeaMontenevera::GIFT]==true
  })
end
