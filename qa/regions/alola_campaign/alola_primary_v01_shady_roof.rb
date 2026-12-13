# frozen_string_literal: true
require_relative "alola_primary_v01_shady_clues"
module BlueAlolaV01ShadyRoof
  P=BlueAlolaV01ShadyClues
  X=P::X
  L=P::L
  A=P::A
  INV=P::INV
  FIELD=:@blue_alola_v01_shady_roof
  HOOK=:blue_alola_v01_shady_roof_grunt
  TYPE=:ALOLAN_USUM_SKULL_GRUNT_WOMAN
  TEAM=%i[SPINARAK PAWNIARD GOLBAT].freeze
  PORTS={
    into_roof:[6070,[34,67],8,[29,42],[29,41],2,"Alola V01: Andar superior para varanda",[0,6105,10,12,2,0]],
    out_roof:[6105,[44,21],1,[10,11],[10,12],8,"Alola V01: Varanda para andar superior",[0,6070,29,41,8,0]],
    into_lair:[6105,[44,21],2,[34,8],[34,9],8,"Alola V01: Janela para o quarto de Guzma",[0,6070,16,65,8,0]],
    out_lair:[6070,[34,67],9,[16,66],[16,65],2,"Alola V01: Quarto de Guzma para telhado",[0,6105,34,9,2,0]],
  }.freeze
  ACTORS={
    roof_guard:[6105,[44,21],3,[30,15],[30,14],2,"Alola V01: Recruta no telhado","NPC_USUM_Skull_Grunt_Woman"],
    lair_guard_left:[6070,[34,67],10,[14,63],[14,64],8,"Alola V01: Recruta junto ao quarto de Guzma","NPC_USUM_Skull_Grunt_Man"],
    lair_guard_right:[6070,[34,67],11,[18,63],[18,64],8,"Alola V01: Recruta à direita do quarto","NPC_USUM_Skull_Grunt_Man"],
  }.freeze
  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end
    def ready?; P.passwords_given? && File.file?("Data/Map6105.rxdata"); end
    def state
      return nil unless ready?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n={roof:false,guard:false,lair:false} if n.nil?
      n if n.is_a?(Hash) && n.keys.sort==%i[guard lair roof] &&
        n.values.all? { |b| [true,false].include?(b) } && (n[:roof] || (!n[:guard] && !n[:lair]))
    end
    def set(k); $PokemonGlobal.instance_variable_set(FIELD,state.merge(k=>true)); end
    def lair_ready?; state && state[:lair]; end
    def port?(key)
      st=state
      return false unless st
      return false if key==:out_lair && !st[:lair]
      return false if [:into_lair,:out_roof].include?(key) && !st[:roof]
      *args,to=PORTS.fetch(key)
      e=X.actor(*args)
      return false unless e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01ShadyRoof.#{key}?"],to,[],[]])
      set(:roof) if key==:into_roof
      set(:lair) if key==:into_lair
      true
    end
    def into_roof?; port?(:into_roof); end
    def out_roof?; port?(:out_roof); end
    def into_lair?; port?(:into_lair); end
    def out_lair?; port?(:out_lair); end

    def owns?(key)
      *args,sprite=ACTORS.fetch(key)
      e=X.actor(*args)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01ShadyRoof.#{key}"],[]])
    end
    def roof_guard; @outcome=battle; end
    def battle
      armed=false
      st=state
      return :blocked unless st && st[:roof] && owns?(:roof_guard)
      return :already_won if st[:guard]
      return :already_won if defined?(BlueAlolaV01ShadyGuzma) && BlueAlolaV01ShadyGuzma.rescued?
      return :unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless GameData::TrainerType.exists?(TYPE) && TEAM.all? { |sp| GameData::Species.exists?(sp) }
      return :declined unless ask("Batalhar com a recruta que vigia o telhado?")
      tr=NPCTrainer.new("Recruta",TYPE,0)
      tr.party=TEAM.map do |sp|
        mon=Pokemon.new(sp,38)
        mon.gender=1
        mon
      end
      tr.lose_text="Cuidado onde pisa!"
      armed=@active=true
      seen=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| seen=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(tr)
      A.need(seen==[d,true] && state==st && owns?(:roof_guard),"Shady roof grunt battle action lost ownership")
      return :retry if d==2
      A.need(d==1,"roof guard not beaten")
      set(:guard)
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
    def lair_guard_left; @outcome=warn_lair(:lair_guard_left); end
    def lair_guard_right; @outcome=warn_lair(:lair_guard_right); end
    def warn_lair(key)
      return :blocked unless lair_ready? && owns?(key)
      say("Recruta: O chefe da Team Skull está adiante.")
      :warned
    end
  end
end
