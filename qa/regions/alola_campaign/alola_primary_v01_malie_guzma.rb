# frozen_string_literal: true
require_relative "alola_primary_v01_sophocles_trial"

module BlueAlolaV01MalieGuzma
  P=BlueAlolaV01UlaulaArrival
  S=BlueAlolaV01SophoclesTrial
  W=P::W
  X=P::X
  L=P::L
  A=P::A
  INV=P::INV
  HOOK=:blue_alola_v01_guzma_in_malie
  FIELD=:@blue_alola_v01_malie_guzma
  TYPE=:ALOLAN_USUM_GUZMA
  MASK=S::MASK
  GIFTS={"ROWLET"=>:DECIDIUMZ,"LITTEN"=>:INCINIUMZ,"POPPLIO"=>:PRIMARIUMZ}.freeze
  ROSTER=[
    [:GOLISOPOD,0,34,0,:EMERGENCYEXIT,[:SUCKERPUNCH,:RAZORSHELL,:FIRSTIMPRESSION],nil],
    [:MASQUERAIN,0,34,0,:INTIMIDATE,[:AIRSLASH,:BUGBUZZ,:ICYWIND],nil]
  ].freeze
  SCENE_IDS=[3,4,5].freeze
  GUZMA=[6057,[75,64],3,[52,27],[52,28],8,"Alola V01: Guzma em Malie"].freeze
  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def say(line); P.say(line); end
    def ask; pbConfirmMessage("Enfrentar Guzma?"); end
    def state
      return nil unless P.state==3 && S.mask_given?
      v=$PokemonGlobal.instance_variable_get(FIELD)
      v=0 if v.nil?
      v if (0..3).include?(v)
    end
    def update(v); $PokemonGlobal.instance_variable_set(FIELD,v); end
    def route11_ready?; state && state>=2; end
    def ready_for_return?; !state.nil?; end
    def gift
      old=BlueAlolaV01Route5Story.state
      old && GIFTS[old["starter"]]
    end

    def cast(on)
      SCENE_IDS.each do |id|
        $game_self_switches[[6057,id,"B"]]=on
      end
      $game_map.need_refresh=true
    end

    def owns_boss?
      e=X.actor(*GUZMA)
      e && e.character_name=="NPC_USUM_Guzma" &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01MalieGuzma.guzma"],[]])
    end

    def kukui
      return :blocked unless P.owns?(:kukui) && ready_for_return?
      if state==0
        return :missing_mask unless $bag.has?(MASK)
        before=INV.inventory
        return :missing_mask unless $bag.remove(MASK,1)
        A.need(INV.inventory==before.reject { |i,_| i==MASK } && before[MASK]==1,
          "Kukui mask was not returned exactly once")
        update(1)
        cast(true)
        say("Kukui: Minha máscara! Obrigado por trazê-la de volta. Parece que a Team Skull tem algo a dizer.")
        say("Guzma: Liga Pokémon? A gente nem precisa disso! Quanto a você, quer mesmo continuar o desafio das ilhas?")
        return :mask_returned
      end
      return :awaiting_guzma if state==1
      return :already_awarded if state==3
      item=gift
      return :missing_catalog unless item && GameData::Item.exists?(item) && GameData::Item.get(item).has_flag?("ZCrystal")
      before=INV.inventory
      unless before.fetch(item,0)>0 || ($bag.can_add?(item,1) && $bag.add(item,1))
        A.need(INV.inventory==before,"Kukui's deferred starter crystal changed other items")
        return :bag_full
      end
      A.need(INV.inventory==before.merge(item=>[1,before.fetch(item,0)].max),"Kukui duplicated starter crystal")
      update(3)
      say("Kukui: Um Cristal Z para a evolução final do Pokémon que escolheu no início!")
      :awarded
    end

    def register_type
      return true if GameData::TrainerType.exists?(TYPE)
      return false unless pbResolveBitmap("Graphics/Trainers/#{TYPE}")
      GameData::TrainerType.register(id:TYPE,real_name:"Chefe da Team Skull",gender:0,base_money:120,skill_level:100)
      GameData::TrainerType.exists?(TYPE)
    end

    def guzma
      @outcome=battle
    end

    def battle
      armed=false
      return :blocked unless state==1 && owns_boss? && !active? && !$DEBUG && !$PokemonGlobal.partner &&
        $player.able_party.any? && $game_temp.battle_rules.empty? && !BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless register_type
      party=ROSTER.map { |row| W.build(row) }
      return :missing_catalog if party.any?(&:nil?)
      return :declined unless ask
      npc=NPCTrainer.new("Guzma",TYPE,0)
      npc.party=party
      npc.lose_text="Guzma, o que deu em você?!"
      @active=armed=true
      seen=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| seen=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(npc)
      A.need(seen==[d,true] && owns_boss? && state==1,"Guzma result did not belong to the Malie Garden actor")
      return :retry if d==2
      A.need(d==1,"Guzma was not beaten in native battle")
      say("Guzma: Não vou esquecer esta batalha. E você, Hau, só está nessa porque seu avô é um kahuna?")
      update(2)
      cast(false)
      say("Lillie: Encontrei Acerola! Ela conhece o caminho para o próximo desafio.")
      say("Acerola: Sigam pela Rota 11, ao sul de Malie.")
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
  end
end
