# frozen_string_literal: true
require_relative "alola_primary_v01_vast_poni_third"
require_relative "alola_primary_v01_poni_wilds_trainers"
module BlueAlolaV01VastPoniFinalValley
  T=BlueAlolaV01VastPoniThird
  X=T::X
  L=T::L
  A=T::A
  B=BlueAlolaV01PoniWildsTrainers
  INV=B::INV
  FIELD=:@blue_alola_v01_vast_poni_final_valley
  HOOK=:blue_alola_v01_vast_poni_final_valley_end
  ORDER=[:hiroshi,:heather,:eric,:lillie].freeze
  ACTORS={
    hiroshi:[11,[40,14],[40,15],"Hiroshi no vale final do cânion","NPC_USUM_AceTrainer_Man","fight(:hiroshi)"],
    heather:[12,[41,12],[41,13],"Heather no vale final do cânion","NPC_USUM_Veteran_Woman","fight(:heather)"],
    eric:[13,[42,9],[42,10],"Eric no vale final do cânion","NPC_USUM_Veteran_Man","fight(:eric)"],
    lillie:[14,[42,6],[42,7],"Lillie no portão da prova sem capitão","AlolaV01LillieKanto","lillie"],
  }.freeze
  TYPES={
    hiroshi:["Hiroshi",:ALOLAN_USUM_ACETRAINER_MAN,0,68],
    heather:["Heather",:ALOLAN_USUM_VETERAN_WOMAN,1,88],
    eric:["Eric",:ALOLAN_USUM_VETERAN_MAN,0,88],
  }.freeze
  TEAMS={
    hiroshi:[[:GRAVELER,1,47,0,nil],[:LAPRAS,0,48,0,nil]],
    heather:[[:TALONFLAME,0,48,1,nil],[:WAILORD,0,48,1,nil],[:GLACEON,0,48,0,nil]],
    eric:[[:NOCTOWL,0,48,0,nil],[:FLYGON,0,48,0,nil],[:SLOWKING,0,48,0,nil],[:GENGAR,0,48,0,nil]],
  }.freeze
  class << self
    attr_reader :outcome,:battle_key
    def active?; !!@battle_key; end
    def say(line); pbMessage(line.dup); end
    def state
      return nil unless T.cleared?
      s=$PokemonGlobal.instance_variable_get(FIELD) || []
      s if s.is_a?(Array) && s.size<=ORDER.size && s==ORDER.take(s.size)
    end
    def trial_ready?; state==ORDER; end
    def owns?(key)
      i,xy,st,label,art,call=ACTORS.fetch(key)
      e=X.actor(6079,[52,43],i,xy,st,8,"Alola V01: "+label)
      e && e.character_name==art &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01VastPoniFinalValley.#{call}"],[]])
    end
    def fight(key)
      armed=false
      @outcome=:blocked
      s=state
      return unless s && TYPES.key?(key) && owns?(key)
      return @outcome=:already_won if s.include?(key)
      return unless ORDER[s.size]==key
      return @outcome=:unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      t=B.trainer(TYPES.fetch(key),TEAMS.fetch(key))
      return @outcome=:missing_catalog unless t
      @battle_key=key
      armed=true
      receipt=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| receipt=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(t)
      A.need(receipt==[d,true] && state==s && owns?(key),"canyon valley trainer lost its physical event")
      return @outcome=:retry if d==2
      A.need(d==1,"third gallery valley demands actual trainer wins")
      $PokemonGlobal.instance_variable_set(FIELD,s+[key])
      @outcome=:won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @battle_key=nil
      end
    end
    def lillie
      @outcome=:blocked
      s=state
      return unless s && owns?(:lillie)
      return @outcome=:already_healed if trial_ready?
      return unless s==ORDER.take(3)
      $player.party.each(&:heal)
      say("Lillie: Este é o portão da primeira prova de Alola. Não há capitão aqui; você pode seguir quando estiver pronto.")
      $PokemonGlobal.instance_variable_set(FIELD,s+[:lillie])
      @outcome=:healed
    end
  end
end
