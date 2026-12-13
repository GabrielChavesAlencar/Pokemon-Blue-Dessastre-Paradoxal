# frozen_string_literal: true
require_relative "alola_primary_v01_route13"

module BlueAlolaV01TapuVillage
  P=BlueAlolaV01Route13
  X=P::X
  L=P::L
  A=P::A
  INV=P::INV
  MAP=6007
  FIELD=:@blue_alola_v01_tapu_village
  STEP=:blue_alola_v01_tapu_recon_step
  HOOK=:blue_alola_v01_tapu_angus_result
  ABILITY_FIELD=:@blue_alola_v01_owned_ability_activated
  MIN_MATCHES=160
  TYPE=:ALOLAN_USUM_VETERAN_MAN
  ROSTER=[[:SHELGON,36],[:SLIGGOO,36],[:GABITE,36]].freeze
  GIFT=:CHOICESPECS
  EDITIONS={"ULTRA_SUN"=>%w[Dulse Zossie],"ULTRA_MOON"=>%w[Phyco Soliera]}.freeze
  PORTS={
    into_village:[6022,[46,33],8,[0,17],[1,17],4,"Alola V01: Rota 13 para Tapu Village",[0,6007,76,14,4,0]],
    out_village:[6007,[78,42],1,[77,14],[76,14],6,"Alola V01: Tapu Village para Rota 13",[0,6022,1,17,6,0]],
  }.freeze
  ACTORS={
    hau:[2,[53,4],[53,5],8,"Hau diante de Lanakila","NPC_USUM_Hau"],
    angus:[3,[39,14],[39,15],8,"Veterano Angus de Tapu Village","NPC_USUM_Veteran_Man"],
    lanakila:[4,[53,1],[53,2],8,"Vigia da escadaria de Lanakila","NPC 01"],
  }.freeze
  class << self
    attr_reader :active,:outcome
    def say(line); pbMessage(line.dup); end
    def ask; pbConfirmMessage("Aceitar o desafio de Angus?"); end
    def ready?; P.warned? && File.file?("Data/Map#{MAP}.rxdata"); end
    def edition
      st=BlueAlolaV01MeadowPath.state
      st && st["edition"] if st && EDITIONS.key?(st["edition"])
    end
    def state
      return nil unless ready? && edition
      v=$PokemonGlobal.instance_variable_get(FIELD)
      v={seen:false,veteran:false,gift:false} if v.nil?
      v if v.is_a?(Hash) && v.keys.sort==%i[gift seen veteran] &&
        v.values.all? { |b| b==false || b==true } && (!v[:gift] || v[:veteran])
    end
    def set(k); $PokemonGlobal.instance_variable_set(FIELD,state.merge(k=>true)); end
    def recon_seen?; state && state[:seen]; end
    def local_map?; $game_map && $game_map.map_id==MAP && [$game_map.width,$game_map.height]==[78,42]; end
    def port?(key)
      return false unless state
      *args,to=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01TapuVillage.#{key}?"],to,[],[]])
    end
    def into_village?; port?(:into_village); end
    def out_village?; port?(:out_village); end

    def live_actor(key)
      return nil unless local_map?
      id,xy,_,_,label,sprite=ACTORS.fetch(key)
      e=$game_map.events[id]
      e if e && [e.x,e.y]==xy && e.name=="Alola V01: "+label && e.character_name==sprite &&
        e.trigger==0 && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01TapuVillage.#{key}"],[]])
    end
    def owns?(key)
      id,xy,at,face,label,*_=ACTORS.fetch(key)
      e=X.actor(MAP,[78,42],id,xy,at,face,"Alola V01: "+label)
      e && e.equal?(live_actor(key))
    end
    def recon
      return :blocked unless state && !recon_seen? && live_actor(:hau)
      pair=EDITIONS.fetch(edition)
      say("Hau: Aquela escadaria leva ao Monte Lanakila. É lá que estão construindo a Liga!")
      say("#{pair[0]}: Procuramos Necrozma. Ele pode roubar a luz de um mundo inteiro.")
      say("#{pair[1]}: Se virem algo diferente, tomem cuidado. Ainda precisamos investigar.")
      set(:seen)
      :warned
    end
    def nearby_step
      return unless local_map? && $game_player && $scene.is_a?(Scene_Map) &&
        (51..55).cover?($game_player.x) && (3..6).cover?($game_player.y) &&
        !$game_temp.player_transferring && !pbMapInterpreterRunning?
      @outcome=recon if state && !recon_seen?
    end
    def hau
      @outcome=:blocked
      return unless state && owns?(:hau)
      @outcome=recon_seen? ? :already_warned : recon
    end
    def lanakila
      @outcome=:blocked
      return unless recon_seen? && owns?(:lanakila)
      say("Vigia: A Liga ainda está em construção. O alto de Lanakila não está liberado.")
      @outcome=:sealed
    end

    def trainer_matches
      return 0 unless $stats && $stats.respond_to?(:trainer_battles_won) && $stats.respond_to?(:trainer_battles_lost)
      $stats.trainer_battles_won.to_i+$stats.trainer_battles_lost.to_i
    end
    def veteran_eligible?
      trainer_matches>=MIN_MATCHES && $PokemonGlobal.instance_variable_get(ABILITY_FIELD)==true
    end
    def record_player_ability(battler)
      return unless $PokemonGlobal && $game_map && (6000..6102).cover?($game_map.map_id) &&
        battler && battler.pbOwnedByPlayer? && !$DEBUG
      $PokemonGlobal.instance_variable_set(ABILITY_FIELD,true)
    end
    def install_ability_witness!
      Battle.prepend(AbilityWitness) unless Battle.ancestors.include?(AbilityWitness)
    end

    def angus
      @outcome=battle_angus
    end
    def battle_angus
      armed=false
      cur=state
      return :blocked unless cur && owns?(:angus) && !active && !$DEBUG && !$PokemonGlobal.partner &&
        $player.able_party.any? && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
      return award if cur[:veteran]
      unless veteran_eligible?
        say("Angus: Volte depois de enfrentar #{MIN_MATCHES} treinadores e ativar uma habilidade da sua equipe em batalha.")
        return :requirements
      end
      return :missing_catalog unless ROSTER.all? { |sp,_l| GameData::Species.exists?(sp) }
      unless GameData::TrainerType.exists?(TYPE)
        return :missing_catalog unless pbResolveBitmap("Graphics/Trainers/#{TYPE}")
        GameData::TrainerType.register(id:TYPE,real_name:"Veterano",gender:0,base_money:88,skill_level:80)
      end
      return :declined unless ask
      npc=NPCTrainer.new("Angus",TYPE,0)
      npc.party=ROSTER.map do |sp,lv|
        pk=Pokemon.new(sp,lv)
        pk.gender=0
        pk
      end
      npc.lose_text="Você lutou muito bem!"
      @active=armed=true
      witness=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| witness=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(npc)
      A.need(witness==[d,true] && state==cur && owns?(:angus),"Angus native result not witnessed")
      return :retry if d==2
      A.need(d==1,"Angus challenge did not record victory")
      set(:veteran)
      award
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
    def award
      return :already_given if state[:gift]
      return :missing_catalog unless GameData::Item.exists?(GIFT)
      previous=INV.inventory
      return :bag_full unless $bag.can_add?(GIFT,1) && $bag.add(GIFT,1)
      A.need(INV.inventory==previous.merge(GIFT=>previous.fetch(GIFT,0)+1),"Angus gave wrong Choice Specs quantity")
      set(:gift)
      say("Angus: Fique com estes Choice Specs pela vitória.")
      :given
    end
    def install!
      return false unless P.install!
      install_ability_witness!
      EventHandlers.add(:on_player_step_taken_can_transfer,STEP,proc { |handled| nearby_step unless handled[0] })
      true
    end
  end
  module AbilityWitness
    def pbShowAbilitySplash(battler,delay=false,log_trigger=true)
      BlueAlolaV01TapuVillage.record_player_ability(battler) if log_trigger
      super
    end
  end
end
