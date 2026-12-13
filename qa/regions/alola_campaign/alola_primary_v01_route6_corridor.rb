# frozen_string_literal: true
require_relative "alola_primary_v01_brooklet_trial"

module BlueAlolaV01Route6Corridor
  B=BlueAlolaV01BrookletTrial
  A=B::A
  X=B::X
  L=B::L
  FIELD=:@blue_alola_v01_royal_access
  HOOK=:blue_alola_v01_r6_grunt_end
  TYPE=:ALOLAN_USUM_SKULL_GRUNT_MAN
  MOVES=[:DISABLE,:CONFUSION,:HEADBUTT,:POISONGAS].freeze
  PORTS={
    into_route6:[6043,[56,38],7,[47,35],[47,34],2,"Alola V01: Sudowoodo no sul do Rancho",[0,6015,17,1,2,0]],
    out_route6:[6015,[32,40],1,[17,0],[17,1],8,"Alola V01: Rota 6 para Rancho",[0,6043,47,34,8,0]],
    into_royal:[6015,[32,40],2,[26,19],[25,19],6,"Alola V01: Rota 6 para Royal Avenue",[0,6004,1,32,6,0]],
    out_royal:[6004,[68,43],1,[0,32],[1,32],4,"Alola V01: Royal Avenue para Rota 6",[0,6015,25,19,4,0]]
  }.freeze
  ACTORS={
    sudowoodo:[6043,[56,38],7,[47,35],[47,34],2,"Alola V01: Sudowoodo no sul do Rancho","object_SUDOWOODO"],
    hapu:[6015,[32,40],3,[23,18],[23,19],8,"Alola V01: Hapu na Rota 6","NPC_USUM_HAPU"],
    grunt:[6015,[32,40],4,[24,18],[24,19],8,"Alola V01: Recruta Skull na Rota 6","AlolaV01SkullGrunt"],
    dome_hint:[6004,[68,43],2,[28,16],[28,17],8,"Alola V01: Fachada do Domo de Batalha",""]
  }.freeze

  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def ask; pbConfirmMessage("Recruta Skull: Vai atrapalhar a gente?"); end
    def say(line); pbMessage(line.dup); end

    def state
      return nil unless B.trial_complete?
      flags=[[:sudowoodo,6043,7],[:grunt,6015,4]]
      progress=flags.filter_map { |label,mid,id| label if $game_self_switches[[mid,id,"A"]]==true }
      row=$PokemonGlobal.instance_variable_get(FIELD) || []
      return nil unless row==progress && (!row.include?(:grunt) || row.include?(:sudowoodo))
      return nil unless ($game_self_switches[[6043,8,"A"]]==true)==row.include?(:sudowoodo) &&
        ($game_self_switches[[6015,5,"A"]]==true)==row.include?(:grunt)
      row.dup.freeze
    end

    def owns?(action)
      *args,graphic=ACTORS.fetch(action)
      e=X.actor(*args)
      e && e.character_name==graphic &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01Route6Corridor.#{action}"],[]])
    end

    def ready?
      ids=[6043,6015,6004]
      paths=ids.map { |i| "Data/Map#{i}.rxdata" }
      return false unless paths.all? { |p| File.file?(p) }
      stamp=paths.map { |p| [File.size(p),File.mtime(p)] }
      return @ready if @stamp==stamp
      maps=ids.zip(paths.map { |p| load_data(p) }).to_h
      @ready= maps.values.map(&:tileset_id).uniq.one? && PORTS.all? { |key,(mid,size,id,xy,_,_,label,args)|
        m=maps.fetch(mid)
        e=m.events[id]
        p=e && e.pages.last
        [m.width,m.height]==size && e && [e.name,e.x,e.y]==[label,*xy] &&
          p && p.trigger==0 && p.graphic.opacity==0 &&
          L.exact_commands?(p.list,[111,201,412,0],[[12,"BlueAlolaV01Route6Corridor.#{key}?"],args,[],[]])
      }
      @stamp=stamp
      @ready
    rescue Errno::ENOENT,NoMethodError,TypeError,ArgumentError
      false
    end

    def pass?(key)
      row=state
      return false unless row && row.include?(:sudowoodo) && ready? && !$PokemonGlobal.surfing &&
        (![:into_royal,:out_royal].include?(key) || row.include?(:grunt))
      *args,dest=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.character_name.empty? && e.opacity==0 &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01Route6Corridor.#{key}?"],dest,[],[]])
    end
    def into_route6?; pass?(:into_route6); end
    def out_route6?; pass?(:out_route6); end
    def into_royal?; pass?(:into_royal); end
    def out_royal?; pass?(:out_royal); end

    def forest_hint; say("O outro Sudowoodo observa você."); end
    def grunt_hint; say("O recruta não deixa ninguém seguir para a avenida."); end

    def sudowoodo
      @outcome=:blocked
      return unless owns?(:sudowoodo)
      row=state
      unless row==[] && ready?
        say("Os Sudowoodo continuam no caminho.")
        return
      end
      say("Você mostrou o Waterium Z. Os Sudowoodo saíram do caminho.")
      $PokemonGlobal.instance_variable_set(FIELD,[:sudowoodo].freeze)
      [7,8].each { |id| $game_self_switches[[6043,id,"A"]]=true }
      $game_map.need_refresh=true
      @outcome=:cleared
    end

    def hapu
      @outcome=:blocked
      return unless owns?(:hapu) && state
      if state.include?(:grunt)
        say("Hapu: Obrigada pela ajuda. Você devia conhecer o Battle Royal Dome, na avenida.")
        @outcome=:after
      else
        say("Hapu: Esses recrutas estão mexendo com Drifloon. Não vou deixar que levem o Pokémon.")
        @outcome=:before
      end
    end

    def grunt; @outcome=fight; end
    def fight
      armed=false
      row=state
      return :unavailable unless row==[:sudowoodo] && ready? && owns?(:grunt) && !active? &&
        $player.able_party.any? && !$DEBUG && $game_temp.battle_rules.empty? &&
        !BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless GameData::TrainerType.exists?(TYPE) &&
        GameData::Species.exists?(:DROWZEE) && GameData::Ability.exists?(:INSOMNIA) &&
        MOVES.all? { |m| GameData::Move.exists?(m) }
      say("Recruta Skull: Quer impedir a gente de levar o Drifloon?")
      return :declined unless ask
      mon=Pokemon.new(:DROWZEE,17)
      mon.gender=0
      mon.ability=:INSOMNIA
      mon.item=nil
      mon.moves=MOVES.map { |m| Pokemon::Move.new(m) }
      foe=NPCTrainer.new("Recruta",TYPE,0)
      foe.party=[mon]
      foe.lose_text="Nem precisava ter chamado reforço!"
      @active=armed=true
      decision=nil
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| decision=d if can_lose })
      result=TrainerBattle.start_core(foe)
      A.need(result==decision && owns?(:grunt) && state==row,"wrong Drowzee battle result owner")
      return :retry if result==2
      A.need(result==1,"No native victory in the Route 6 Skull encounter")
      say("Os recrutas foram embora. Drifloon está a salvo.")
      $PokemonGlobal.instance_variable_set(FIELD,[:sudowoodo,:grunt].freeze)
      [4,5].each { |i| $game_self_switches[[6015,i,"A"]]=true }
      $game_map.need_refresh=true
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end

    def dome_hint
      @outcome=:blocked
      return unless owns?(:dome_hint) && state&.include?(:grunt)
      say("A fachada do Battle Royal Dome dá para a praça. A entrada ainda está fechada nesta candidata.")
      @outcome=:sealed
    end
  end
end
