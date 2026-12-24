
module PaldeaArtazonRoad
  H=PaldeaTreasureHunt
  LINKS={
    8014=>[60,18,6,"Paldea: Artazon via South Province Area Three [QA]"].freeze,
    8004=>[1,29,4,"Paldea: South Province Area Three via Artazon [QA]"].freeze,
  }.freeze

  def self.allow?(id,event)
    row=LINKS[$game_map&.map_id]
    return false unless row && [$game_player.x,$game_player.y,$game_player.direction]==row.first(3) &&
                        H::F.owner?($game_map,event,id,row.last)
    return true if H.briefed?($PokemonGlobal)
    pbMessage("Participe do anúncio da Caça ao Tesouro antes de seguir.")
    false
  end
end

# Only owned Artazon NPC events can mutate the Gym Test's regional ledger.
module PaldeaArtazonSunflora
  H=PaldeaTreasureHunt
  A=H::A
  F=H::F
  MAP=8004
  KEY="paldea.artazon.sunflora.v1".freeze
  DESK="Paldea: Artazon Sunflora registration [QA]".freeze
  TOTAL=10
  BATTLES=[3,7,10].freeze
  LABELS=(1..TOTAL).to_h { |n| [n,"Paldea: Artazon Sunflora #{n} [QA]".freeze] }.freeze

  def self.state(world)
    s=A.current_state(world)[KEY]
    ok=s.nil? || s.is_a?(Hash) && s.keys.sort==[:found,:phase] &&
      [:collecting,:complete].include?(s[:phase]) &&
      s[:found].is_a?(Array) && s[:found].uniq==s[:found] &&
      s[:found].all? { |n| LABELS.key?(n) } &&
      (s[:phase]!=:complete || s[:found].length==TOTAL)
    raise ArgumentError, "Unrecognized Artazon Gym Test state" unless ok
    s
  end

  def self.complete?(world)
    H.briefed?(world) && state(world)&.fetch(:phase)==:complete
  end

  def self.write(world,snapshot,phase,found)
    return false unless A.current_state(world)==snapshot
    world.instance_variable_set(A::STORE,
      snapshot.merge(KEY=>{phase:phase,found:found.dup.freeze}.freeze).freeze)
    true
  end

  def self.facing?(hero,event)
    delta={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}[hero.direction]
    delta && [hero.x+delta[0],hero.y+delta[1]]==[event.x,event.y]
  end

  def self.interact(world:,map:,event:,id:,hero:,step:,battle:,reset:)
    label=step==:desk ? DESK : LABELS[step]
    return :wrong_owner unless label && map&.map_id==MAP && F.owner?(map,event,id,label) && facing?(hero,event)
    return :briefing_required unless H.briefed?(world)
    return :busy if @engaged
    @engaged=true
    begin
      snapshot=A.current_state(world)
      s=state(world)
      if step==:desk
        return :already_complete if complete?(world)
        return write(world,snapshot,:collecting,[]) ? :registered : :unfinished unless s
        return :continue_search unless s[:found].length==TOTAL
        return write(world,snapshot,:complete,s[:found]) ? :complete : :unfinished
      end
      return :registration_required unless s
      return :already_found if s[:found].include?(step)
      if BATTLES.include?(step)
        answer=battle.call
        return :unfinished unless A.current_state(world)==snapshot
        if answer==2
          reset.call
          return :lost_retry
        end
        return :unfinished unless answer==1
      end
      write(world,snapshot,:collecting,s[:found]+[step]) ? :found : :unfinished
    ensure
      @engaged=false
    end
  end

  def self.native_battle
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty? ||
      !GameData::Species.exists?(:SUNFLORA)
    mon=Pokemon.new(:SUNFLORA,14)
    begin
      %w[single canLose cannotRun noPartner disablePokeBalls].each { |rule| setBattleRule(rule) }
      setBattleRule("outcomeVar",0)
      PaldeaArtazonEncounter.run(mon) { WildBattle.start_core(mon) }
    ensure
      $game_temp.clear_battle_rules
    end
  end

  def self.run(id,event,step)
    result=interact(world:$PokemonGlobal,map:$game_map,event:event,id:id,hero:$game_player,step:step,
      battle:method(:native_battle),reset:-> { $player.heal_party })
    case result
    when :registered
      pbMessage("Encontre dez Sunflora pelas ruas de Artazon. Depois, volte para concluir a prova.")
    when :continue_search
      pbMessage("Sunflora encontrados: #{state($PokemonGlobal)[:found].length}/#{TOTAL}.")
    when :complete
      pbMessage("Todos os Sunflora voltaram! Você concluiu a prova de Artazon.")
    when :registration_required
      pbMessage("Inscreva-se na prova de Artazon antes de procurar os Sunflora.")
    when :found, :already_found
      $game_self_switches[[MAP,id,"A"]]=true
      $game_map.need_refresh=true
      pbMessage("Sunflora encontrado! #{state($PokemonGlobal)[:found].length}/#{TOTAL}.") if result==:found
    when :lost_retry
      pbMessage("Sua equipe se recuperou. Volte para tentar novamente.")
    end
    result
  end
end

# Artazon's native singles challenge, behind the ten-Sunflora Gym Test.
module PaldeaArtazonBrassius
  Q=PaldeaArtazonSunflora
  A=Q::A
  F=Q::F
  MAP=8004
  STAND=[33,35].freeze
  ACTOR=[33,34].freeze
  NAME="Paldea: Brassius at the Artazon battle court [QA]".freeze
  WON="paldea.artazon.brassius.won.v1".freeze
  TM="paldea.artazon.brassius.trailblaze.v1".freeze
  TRAINER=:PALDEA_QA_BRASSIUS
  ITEM=:PALDEA_TM020_TRAILBLAZE
  WIN=3060
  TEAM=[
    [:PETILIL,16,:OWNTEMPO,[:SLEEPPOWDER,:MEGADRAIN].freeze,1,nil].freeze,
    [:SMOLIV,16,:EARLYBIRD,[:TACKLE,:RAZORLEAF].freeze,1,nil].freeze,
    [:SUDOWOODO,17,:STURDY,[:TRAILBLAZE,:ROCKTHROW].freeze,0,:GRASS].freeze,
  ].freeze

  def self.badge?(global)
    Q.complete?(global) && A.current_state(global)[WON]==true
  end

  def self.reward(global,bag,compatible)
    return :no_badge unless badge?(global)
    rows=A.current_state(global)
    return :already_claimed if rows[TM]
    return :tm_unavailable unless compatible.call
    return :tm_pending unless bag.can_add?(ITEM,1)
    prior=bag.quantity(ITEM)
    pockets=bag.pockets
    snapshot=Marshal.load(Marshal.dump(pockets))
    begin
      unless bag.add_all(ITEM,1) && bag.quantity(ITEM)==prior+1
        pockets.replace(snapshot)
        return :tm_pending
      end
      global.instance_variable_set(A::STORE,rows.merge(TM=>true).freeze)
    rescue StandardError
      pockets.replace(snapshot)
      return :tm_pending
    end
    :tm_granted
  end

  def self.challenge(global:,map:,event:,id:,player:,hero:,bag:,battle:,heal:,compatible:)
    return :wrong_owner unless map && map.map_id==MAP && F.owner?(map,event,id,NAME) &&
                               [hero.x,hero.y,hero.direction]==[*STAND,8] && [event.x,event.y]==ACTOR
    return :trial_required unless Q.complete?(global)
    return :busy if @engaged
    @engaged=true
    begin
      unless badge?(global)
        before=A.current_state(global)
        result=battle.call(TEAM)
        return :unfinished unless A.current_state(global)==before
        if result==2
          heal.call(player)
          return :lost_retry
        end
        return :unfinished unless result==1
        cash=player.money
        begin
          player.money=cash+WIN
          global.instance_variable_set(A::STORE,before.merge(WON=>true).freeze)
        rescue StandardError
          player.money=cash
          return :payout_failed
        end
      end
      reward(global,bag,compatible)
    ensure
      @engaged=false
    end
  end

  def self.native_active?
    @native_active==true
  end

  module FinalTeraOnly
    def pbRegisterEnemySpecialAction(index)
      result=super
      return result unless PaldeaArtazonBrassius.native_active? && index.odd?
      actor=@battle.battlers[index]
      if actor && actor.species==:SUDOWOODO && actor.tera_type==:GRASS
        if @battle.pbCanTerastallize?(index) && !@battle.pbRegisteredTerastallize?(index)
          @battle.pbRegisterTerastallize(index)
        end
      elsif @battle.pbRegisteredTerastallize?(index)
        @battle.pbUnregisterTerastallize(index)
      end
      result
    end
  end

  def self.native(team)
    return nil if BattleCreationHelperMethods.skip_battle? || !$game_temp.battle_rules.empty?
    return nil unless GameData::TrainerType.exists?(TRAINER) && GameData::Item.exists?(:TERAORB) &&
       Battle::AI.method_defined?(:pbRegisterEnemySpecialAction) && Battle.method_defined?(:pbCanTerastallize?)
    party=team.map do |species,level,ability,moves,gender,tera|
      return nil unless GameData::Species.exists?(species) && GameData::Ability.exists?(ability) &&
                        moves.all? { |m| GameData::Move.exists?(m) }
      {species:species,level:level,ability:ability,ability_index:0,moves:moves.dup,gender:gender,
       no_tera:tera.nil?,tera_type:tera}
    end
    spec=GameData::Trainer.new({id:[TRAINER,"Brassius",0],trainer_type:TRAINER,real_name:"Brassius",version:0,
                               items:[:TERAORB],pokemon:party})
    trainer=spec.to_trainer
    return nil unless trainer.party.length==team.length
    team.zip(trainer.party).each do |entry,foe|
      species,level,ability,=entry
      return nil unless foe.species==species && foe.level==level
      foe.ability=ability
      return nil unless foe.ability_id==ability
    end
    Battle::AI.prepend(FinalTeraOnly) unless Battle::AI.ancestors.include?(FinalTeraOnly)
    %w[single canLose cannotRun noPartner noMoney].each { |rule| setBattleRule(rule) }
    setBattleRule("outcomeVar",0)
    begin
      @native_active=true
      PaldeaArtazonEncounter.run(trainer) { TrainerBattle.start_core(trainer) }
    ensure
      @native_active=false
      $game_temp.clear_battle_rules
    end
  end

  ITEM_FLAG="PaldeaArtazonTrailblaze".freeze
  def self.prepare_tm
    # Regional aliases avoid the donor's differently named/numbered TMs.
    candidate=GameData::Item.try_get(ITEM)
    return candidate.is_TM? && candidate.move==:TRAILBLAZE &&
           candidate.has_flag?(ITEM_FLAG) if candidate
    return false unless GameData::Move.exists?(:TRAILBLAZE)
    donor=GameData::Item.try_get(:TM021)
    return false unless donor && donor.is_machine?
    GameData::Item.register({id:ITEM,real_name:"MT020",real_name_plural:"MT020",
      real_description:"Ensina o golpe Trailblaze.",move: :TRAILBLAZE,
      pocket:donor.pocket,field_use:3,price:0,sell_price:0,
      consumable:false,flags:[ITEM_FLAG]})
    obj=GameData::Item.try_get(ITEM)
    obj && obj.is_TM? && obj.move==:TRAILBLAZE && obj.has_flag?(ITEM_FLAG)
  end

  COURT_EXIT="Paldea: Exit Brassius's court [QA]".freeze

  def self.event?(id,event,label)
    Q::H.briefed?($PokemonGlobal) && $game_map&.map_id==MAP &&
      F.owner?($game_map,event,id,label) && Q.facing?($game_player,event)
  end

  def self.court?(id,event)
    event?(id,event,Q::DESK) && Q.complete?($PokemonGlobal)
  end

  def self.leave_court?(id,event)
    event?(id,event,COURT_EXIT) && [$game_player.x,$game_player.y]==[31,38]
  end

  def self.register
    flag="PaldeaArtazonBrassiusQA"
    existing=GameData::TrainerType.try_get(TRAINER)
    return existing.flags.include?(flag) if existing
    return false unless pbResolveBitmap("Graphics/Trainers/#{TRAINER}") &&
                        pbResolveBitmap("Graphics/Characters/trainer_PALDEA_QA_BRASSIUS")
    GameData::TrainerType.register({id:TRAINER,real_name:"Líder de Ginásio",gender:0,
      base_money:180,skill_level:100,flags:[flag]})
    true
  end

  def self.match(id,event)
    return unless event?(id,event,NAME) && [$game_player.x,$game_player.y,$game_player.direction]==[*STAND,8] && Q.complete?($PokemonGlobal) && register
    already=badge?($PokemonGlobal)
    result=challenge(global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$player,
      hero:$game_player,bag:$bag,battle:method(:native),heal:->(p) { p.heal_party },
      compatible:method(:prepare_tm))
    pbMessage("Brassius: A Insígnia de Planta é sua!") if !already && badge?($PokemonGlobal)
    case result
    when :tm_granted then pbMessage("Brassius: Leve também a MT020, Trailblaze!")
    when :tm_pending then pbMessage("Brassius: Volte quando tiver espaço na Bolsa para a MT020.")
    when :tm_unavailable then pbMessage("Brassius: Sua insígnia está registrada. A MT020 ainda não está disponível.")
    when :lost_retry then pbMessage("Brassius: Recupere sua equipe e volte a me desafiar.")
    end
    result
  end
end

# Item database is in-memory; restore the regional record after a cold Continue
# before opening the bag, including saves that left Paldea after claiming it.
if defined?(EventHandlers)
  EventHandlers.add(:on_enter_map,:paldea_restore_brassius_tm,proc { |_prior|
    gym=PaldeaArtazonBrassius
    world=$PokemonGlobal
    gym.prepare_tm if world && gym::A.current_state(world)[gym::TM]==true
  })
end


# Keep the approved roster inside Artazon's four scripted encounters.
module PaldeaArtazonEncounter
  class WrongRoster < StandardError; end

  def self.details(pokemon)
    [pokemon.species, pokemon.level, pokemon.form, pokemon.ability_id,
     pokemon.moves.map(&:id), pokemon.tera_type]
  end

  def self.run(foe)
    return nil unless $game_map&.map_id == 8004 && $game_temp &&
      !$game_temp.player_transferring && !Thread.current[:paldea_artazon_encounter]
    party=foe.is_a?(Pokemon) ? [foe] : foe.party
    Thread.current[:paldea_artazon_encounter]=[$game_map,$game_temp,foe,party.map { |mon| details(mon) }]
    begin
      yield
    rescue WrongRoster
      pbMessage("A equipe da prova de Artazon não pôde ser carregada.")
      nil
    ensure
      Thread.current[:paldea_artazon_encounter]=nil
    end
  end

  def self.scope
    value=Thread.current[:paldea_artazon_encounter]
    return nil unless value && $game_map.equal?(value[0]) && $game_temp.equal?(value[1])
    value
  end

  def self.construction?
    Thread.current[:paldea_artazon_constructing].equal?(scope) && !scope.nil?
  end

  module Campaign
    def active?
      return false if PaldeaArtazonEncounter.construction?
      super
    end
  end

  module Story
    def enabled?
      return false if PaldeaArtazonEncounter.construction?
      super
    end
  end

  module Creation
    def initialize(*args, **keywords, &block)
      scope=PaldeaArtazonEncounter.scope
      return super unless scope
      foe=scope[2]
      opponents=Array(args[4])
      owned=if foe.is_a?(Pokemon)
        opponents.empty? && Array(args[2])==[foe]
      else
        opponents.length==1 && opponents.first.equal?(foe)
      end
      raise PaldeaArtazonEncounter::WrongRoster unless owned
      previous=Thread.current[:paldea_artazon_constructing]
      Thread.current[:paldea_artazon_constructing]=scope
      begin
        super
      ensure
        Thread.current[:paldea_artazon_constructing]=previous
      end
      actual=pbParty(1).map { |mon| PaldeaArtazonEncounter.details(mon) }
      raise PaldeaArtazonEncounter::WrongRoster unless actual==scope[3]
    end
  end

  module Preparation
    def prepare_battle(battle)
      scope=PaldeaArtazonEncounter.scope
      no_money=scope && battle.trainerBattle? && Array(battle.opponent).length==1 &&
        Array(battle.opponent).first.equal?(scope[2]) && $game_temp.battle_rules["moneyGain"]==false
      result=super
      battle.moneyGain=false if no_money
      result
    end
  end
end

BlueCampaign.singleton_class.prepend(PaldeaArtazonEncounter::Campaign)
BlueStory.singleton_class.prepend(PaldeaArtazonEncounter::Story)
Battle.prepend(PaldeaArtazonEncounter::Creation)
BattleCreationHelperMethods.singleton_class.prepend(PaldeaArtazonEncounter::Preparation)
