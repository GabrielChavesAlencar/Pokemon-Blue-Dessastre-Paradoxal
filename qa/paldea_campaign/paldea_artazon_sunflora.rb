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
      WildBattle.start_core(mon)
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
