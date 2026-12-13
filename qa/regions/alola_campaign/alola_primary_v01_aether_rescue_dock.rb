# frozen_string_literal: true
require_relative "alola_primary_v01_nanu_trial"
require_relative "alola_primary_v01_first_nihilego"

module BlueAlolaV01AetherRescueDock
  T=BlueAlolaV01NanuGrandTrial
  V=BlueAlolaV01AetherVisit
  X=T::X
  L=T::L
  A=T::A
  W=T::W
  FIELD=:@blue_alola_v01_aether_rescue_dock_wins
  HOOK=:blue_alola_v01_aether_rescue_dock
  ENTER=:blue_alola_v01_aether_rescue_dock_enter
  TYPE={man: :ALOLAN_USUM_AETHER_FOUNDATION_EMPLOYEE_MAN,woman: :ALOLAN_USUM_AETHER_FOUNDATION_EMPLOYEE_WOMAN}.freeze
  ACTORS={
    loading: [4,[30,16],[30,17],"Aether: corredor de desembarque",:man],
    crates: [5,[21,12],[21,13],"Aether: pilhas de caixas",:woman],
    west: [6,[7,13],[7,14],"Aether: área de carga",:woman],
    south: [7,[17,17],[17,18],"Aether: corredor sul",:man],
    central: [8,[13,8],[13,9],"Aether: corredor central",:man],
    elevator: [9,[18,6],[18,7],"Aether: guarda do elevador",:man],
  }.freeze
  TEAM={
    loading: [[:DUGTRIO,1,40,0],[:TOUCANNON,0,40,0]],
    crates: [[:KECLEON,0,40,1],[:STOUTLAND,0,40,1]],
    west: [[:ARBOK,0,40,1],[:LURANTIS,0,40,1]],
    south: [[:PARASECT,0,40,0],[:DRIFBLIM,0,40,0],[:SUDOWOODO,0,40,0]],
    central: [[:PRIMEAPE,0,40,0]],
    elevator: [[:ARCANINE,0,41,0]],
  }.freeze

  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def ask; pbConfirmMessage("Embarcar com Gladion e Hau para resgatar Lillie e Nebby?"); end
    def wins
      return nil unless T.rescue_ferry_ready? && V.state==4
      v=$PokemonGlobal.instance_variable_get(FIELD)
      v if v.is_a?(Array) && v.uniq==v && (v-ACTORS.keys).empty?
    end
    def embarked?; !wins.nil?; end
    def cleared?; embarked? && wins.size==ACTORS.size; end
    def ready_to_board?
      T.rescue_ferry_ready? && V.state==4 && V.ready? && !embarked?
    end
    def aboard_dock?
      $game_map && $game_map.map_id==6088 && [$game_map.width,$game_map.height]==[37,23]
    end
    def reveal
      return unless embarked? && aboard_dock?
      [2,3].each { |i| $game_self_switches[[6088,i,"C"]]=true }
      ACTORS.each_value { |a| $game_self_switches[[6088,a[0],"B"]]=true }
      $game_map.need_refresh=true
    end
    def board
      return :blocked unless ready_to_board? && T.owns?(:gladion) && !$PokemonGlobal.surfing &&
        !$game_temp.player_transferring && $scene.is_a?(Scene_Map)
      return :declined unless ask
      return :blocked unless ready_to_board? && T.owns?(:gladion)
      $PokemonGlobal.instance_variable_set(FIELD,[])
      pbFadeOutIn do
        $game_temp.player_new_map_id=6088
        $game_temp.player_new_x=31
        $game_temp.player_new_y=19
        $game_temp.player_new_direction=8
        $scene.transfer_player
        reveal
        $game_map.autoplay
        $game_map.refresh
      end
      A.need(A.position==[6088,31,19] && embarked? && !cleared?,"Gladion's ship went to the wrong Aether dock")
      T.say("Hau: Os funcionários estão bloqueando o caminho até o elevador. Vamos abrir passagem.")
      :boarded
    end
    def owns?(key)
      i,xy,stand,label,gender=ACTORS.fetch(key)
      e=X.actor(6088,[37,23],i,xy,stand,8,"Alola V01: "+label)
      e && e.character_name=="NPC_USUM_Aether_Foundation_Employee_#{gender==:man ? 'Man' : 'Woman'}" &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherRescueDock.interact(:#{key})"],[]])
    end
    def interact(key)
      armed=false
      @outcome=:blocked
      previous=wins
      return unless previous && ACTORS.key?(key) && owns?(key)
      return @outcome=:already_won if previous.include?(key)
      return @outcome=:unavailable if @active || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      gender=ACTORS[key][4]
      type=TYPE.fetch(gender)
      return @outcome=:missing_catalog unless pbResolveBitmap("Graphics/Trainers/#{type}")
      unless GameData::TrainerType.exists?(type)
        GameData::TrainerType.register(id:type,real_name:"Fundação Aether",gender:(gender==:man ? 0 : 1),base_money:48,skill_level:48)
      end
      roster=TEAM.fetch(key).map do |species,form,level,sex|
        next unless GameData::Species.exists?(species) && GameData::Species.get_species_form(species,form).form==form
        p=Pokemon.new(species,level)
        p.form=form if form!=0
        p.gender=sex
        p.reset_moves
        p
      end
      return @outcome=:missing_catalog if roster.any?(&:nil?)
      trainer=NPCTrainer.new("Funcionário Aether",type,0)
      trainer.party=roster
      trainer.lose_text="O elevador não vai detê-lo por muito tempo."
      armed=@active=true
      result=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| result=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(trainer)
      A.need(result==[d,true] && wins==previous && owns?(key),"dock battle left its real actor")
      return @outcome=:retry if d==2
      A.need(d==1,"dock battle did not finish with the real native win")
      $PokemonGlobal.instance_variable_set(FIELD,previous+[key])
      @outcome=:won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
    def install!
      EventHandlers.add(:on_enter_map,ENTER,proc { reveal })
      reveal
      true
    end
  end
end
