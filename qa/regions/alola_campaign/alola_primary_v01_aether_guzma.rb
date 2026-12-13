# frozen_string_literal: true
require_relative "alola_primary_v01_aether_garden"
module BlueAlolaV01AetherGuzma
  G=BlueAlolaV01AetherGarden
  C=G::C
  S=C::S
  X=G::X
  L=G::L
  A=G::A
  W=S::W
  FIELD=:@blue_alola_v01_aether_guzma
  HOOK=:blue_alola_v01_aether_guzma_end
  ORDER=[:golbat,:raticate,:guzma].freeze
  GUZMA=:ALOLAN_USUM_GUZMA
  TYPES={golbat: :ALOLAN_USUM_SKULL_GRUNT_MAN,raticate: :ALOLAN_USUM_SKULL_GRUNT_WOMAN,guzma:GUZMA}.freeze
  ACTORS={
    golbat:[5,[26,20],[26,21],"Recruta Skull da via sul","NPC_USUM_Skull_Grunt_Man","fight(:golbat)"],
    raticate:[6,[26,17],[26,18],"Recruta Skull da via norte","NPC_USUM_Skull_Grunt_Woman","fight(:raticate)"],
    watch:[7,[27,14],[27,15],"Vigia Skull da mansão","NPC_USUM_Skull_Grunt_Man","warning"],
    guzma:[8,[26,12],[26,13],"Guzma em Aether Paradise","AlolaV01SkullGrunt","fight(:guzma)"],
  }.freeze
  GRUNTS={golbat:[:GOLBAT,0,42,0],raticate:[:RATICATE,1,42,0]}.freeze
  TEAM=[
    [:GOLISOPOD,0,45,0,:EMERGENCYEXIT,[:SUCKERPUNCH,:RAZORSHELL,:FIRSTIMPRESSION],nil],
    [:MASQUERAIN,0,45,0,:INTIMIDATE,[:AIRSLASH,:BUGBUZZ,:ICYWIND],nil],
    [:PINSIR,0,45,0,:MOLDBREAKER,[:THROATCHOP,:STORMTHROW,:XSCISSOR,:STONEEDGE],nil],
    [:VIKAVOLT,0,45,0,:LEVITATE,[:FLASHCANNON,:THUNDERBOLT,:BUGBUZZ,:ENERGYBALL],nil],
  ].freeze
  class << self
    attr_reader :outcome,:battle_key
    def active?; !!@battle_key; end
    def say(text); pbMessage(text.dup); end
    def state
      return nil unless G.briefed?
      r=$PokemonGlobal.instance_variable_get(FIELD) || []
      r if r.is_a?(Array) && r.size<=ORDER.size && r==ORDER.take(r.size)
    end
    def admitted?; state==ORDER; end
    def owns?(key)
      i,xy,stand,label,sprite,action=ACTORS.fetch(key)
      e=X.actor(6091,[52,43],i,xy,stand,8,"Alola V01: "+label)
      e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherGuzma.#{action}"],[]])
    end
    def warning
      @outcome=:blocked
      r=state
      return unless r && r.take(2)==ORDER.take(2) && owns?(:watch)
      say("Recruta: Não vou batalhar. Guzma já derrotou Gladion e está logo adiante.")
      @outcome=:warned
    end
    def roster(key)
      return TEAM.map { |row| W.build(row) } if key==:guzma
      sp,form,lv,g=GRUNTS.fetch(key)
      return nil unless GameData::Species.exists?(sp) && GameData::Species.get_species_form(sp,form).form==form
      p=Pokemon.new(sp,lv)
      p.form=form if form!=0
      p.gender=g
      p.reset_moves
      [p]
    end
    def fight(key)
      armed=false
      @outcome=:blocked
      r=state
      return unless r && ORDER[r.size]==key && owns?(key)
      return @outcome=:unavailable if active? || $DEBUG || $PokemonGlobal.partner || $player.able_party.empty? ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      type=TYPES.fetch(key)
      team=roster(key)
      return @outcome=:missing_catalog unless team && !team.any?(&:nil?) && pbResolveBitmap("Graphics/Trainers/#{type}")
      unless GameData::TrainerType.exists?(type)
        GameData::TrainerType.register(id:type,real_name:(key==:guzma ? "Chefe Skull" : "Equipe Skull"),
          gender:(key==:raticate ? 1 : 0),base_money:(key==:guzma ? 120 : 32),skill_level:80)
      end
      say("Guzma: Gladion não conseguiu me deter. E você?") if key==:guzma
      tr=NPCTrainer.new(key==:guzma ? "Guzma" : "Recruta Skull",type,0)
      tr.party=team
      tr.lose_text="Então vá em frente."
      @battle_key=key
      armed=true
      done=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| done=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(tr)
      A.need(done==[d,true] && state==r && owns?(key),"Aether garden lost the original battle witness")
      return @outcome=:retry if d==2
      A.need(d==1,"Aether Skull battle did not finish in a real win")
      $PokemonGlobal.instance_variable_set(FIELD,r+[key])
      $game_self_switches[[6091,ACTORS[key][0],"A"]]=true
      $game_map.need_refresh=true
      say("Guzma: A entrada da mansão está livre. Vai lá.") if key==:guzma
      @outcome=:won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @battle_key=nil
      end
    end
  end
end
