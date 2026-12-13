# frozen_string_literal: true
require_relative "alola_primary_v01_life_corridor"

module BlueAlolaV01OliviaGrandTrial
  P=BlueAlolaV01LifeCorridor
  W=BlueAlolaV01OwnedWild
  A=P::A
  INV=P::P::INV
  FIELD=:@blue_alola_v01_olivia_grand_trial
  HOOK=:blue_alola_v01_olivia_grand_trial_result
  TYPE=:ALOLAN_USUM_OLIVIA
  CRYSTAL=:ROCKIUMZ
  BASE={phase: :ready,stamp:nil,hano:false}.freeze
  TEAM=[
    [:ANORITH,0,27,0,:BATTLEARMOR,[:BUGBITE,:SMACKDOWN,:METALCLAW],nil],
    [:LILEEP,0,27,1,:SUCTIONCUPS,[:GIGADRAIN,:ANCIENTPOWER,:BRINE],nil],
    [:LYCANROC,1,28,0,:VITALSPIRIT,[:BITE,:ROCKTOMB],CRYSTAL]
  ].freeze

  class << self
    def active?; !!@active; end
    def say(line); P.say(line); end
    def ask; pbConfirmMessage("Olivia: Está pronto para a grande prova de Akala?"); end

    def state
      return nil unless P.state==4
      row=$PokemonGlobal.instance_variable_get(FIELD) || BASE
      return nil unless row==BASE || row==BASE.merge(phase: :won) ||
        row=={phase: :complete,stamp:"akala",hano:true}
      row
    end
    def complete?; state && state[:phase]==:complete; end
    def hano_requested?; complete? && state[:hano]; end

    def meet
      row=state
      return :unavailable unless row && P.owns?(:olivia) && !$PokemonGlobal.surfing
      if row[:phase]==:complete
        say("Olivia: O Hano Grand Resort fica a leste de Heahea, depois da ponte.")
        return :already_awarded
      end
      return award(row) if row[:phase]==:won
      fight(row)
    end

    def fight(row)
      armed=false
      return :unavailable if active? || $DEBUG || !$player.able_party.any? ||
        $PokemonGlobal.partner || !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless GameData::TrainerType.exists?(TYPE)
      team=TEAM.map { |r| W.build(r) }
      return :missing_catalog if team.any?(&:nil?)
      say("Olivia: Terminou as três provas de Akala. Agora quero ver o que a sua equipe aprendeu.")
      return :declined unless ask
      return :unavailable unless P.owns?(:olivia) && state==row
      opponent=NPCTrainer.new("Olivia",TYPE,0)
      opponent.party=team
      opponent.lose_text="O vínculo de vocês se mostrou forte."
      stamp=nil
      @active=armed=true
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| stamp=[d,can_lose] })
      setBattleRule("single","canlose","cannotrun","outcomevar",-1)
      result=TrainerBattle.start_core(opponent)
      A.need(stamp==[result,true] && P.owns?(:olivia) && state==row && !$game_temp.player_transferring,
        "Olivia result did not belong to the exact native Ruins actor")
      return :retry if result==2
      A.need(result==1,"Olivia grand trial did not finish in victory")
      $PokemonGlobal.instance_variable_set(FIELD,row.merge(phase: :won).freeze)
      say("Olivia: Você venceu a grande prova. Fale comigo para receber a recompensa.")
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end

    def award(row)
      return :unavailable unless row[:phase]==:won && P.owns?(:olivia) && state==row
      return :missing_catalog unless GameData::Item.exists?(CRYSTAL) &&
        GameData::Item.get(CRYSTAL).has_flag?("ZCrystal")
      bag=INV.inventory
      if bag.fetch(CRYSTAL,0)==0
        unless $bag.can_add?(CRYSTAL,1) && $bag.add(CRYSTAL,1)
          A.need(INV.inventory==bag,"Olivia's deferred reward touched the bag")
          say("Olivia: Seu resultado está registrado. Abra espaço e volte para buscar o Rockium Z.")
          return :bag_full
        end
        A.need(INV.inventory==bag.merge(CRYSTAL=>1),"wrong Lycanroc trial reward")
      end
      $PokemonGlobal.instance_variable_set(FIELD,{phase: :complete,stamp:"akala",hano:true}.freeze)
      say("Olivia: Rockium Z e o selo de Akala são seus. Com o golpe do tipo Pedra certo, use Continental Crush.")
      say("Olivia: Siga ao Hano Grand Resort, a leste do Laboratório de Pesquisa Dimensional.")
      :awarded
    end
  end
end
