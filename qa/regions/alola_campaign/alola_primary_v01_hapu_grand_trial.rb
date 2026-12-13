# frozen_string_literal: true
require_relative "alola_primary_v01_mina_totem"
require_relative "alola_primary_v01_exeggutor_ferry"
module BlueAlolaV01HapuGrandTrial
  M=BlueAlolaV01MinaTotem; T=M::T; F=BlueAlolaV01ExeggutorFerry
  FIELD=:@blue_alola_v01_poni_grand_trial
  CRYSTAL=:GROUNDIUMZ
  TYPE=:ALOLA_V01_HAPU_GRAND_QA
  TEAM=[
    [:GOLURK,0,53,2,:NOGUARD,[:HAMMERARM,:EARTHQUAKE,:SHADOWPUNCH,:STEALTHROCK],nil],
    [:GASTRODON,0,53,1,:STICKYHOLD,[:MUDDYWATER,:MUDBOMB,:RECOVER],nil],
    [:FLYGON,0,53,0,:LEVITATE,[:EARTHPOWER,:DRAGONBREATH],nil],
    [:MUDSDALE,0,54,0,:STAMINA,[:HEAVYSLAM,:EARTHQUAKE,:DOUBLEKICK,:PAYBACK],CRYSTAL],
  ].freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ask; pbConfirmMessage("Enfrentar Hapu na Grande Prova de Poni?"); end
    def ready?; M.hapu_ready? && F.briefed? && BlueAlolaV01ExeggutorFlute.owned?; end
    def state
      return unless ready?
      s=$PokemonGlobal.instance_variable_get(FIELD) || :invited
      s if [:invited,:won,:complete].include?(s)
    end
    def complete?; state==:complete && $bag.has?(CRYSTAL); end
    def stamp; :poni if complete?; end
    def reveal; $game_self_switches[[6078,9,"B"]]=ready? == true; end
    def owns?
      e=T::X.actor(6078,[52,43],9,[22,5],[22,6],8,"Alola V01: Grande Prova de Hapu no patamar")
      e && e.character_name=="NPC_USUM_HAPU" &&
        T::L.exact_commands?(e.list,[355,0],[["BlueAlolaV01HapuGrandTrial.hapu"],[]])
    end
    def hapu
      @outcome=:blocked
      return unless state && owns?
      return @outcome=:already_complete if complete?
      if state==:invited
        return @outcome=:declined unless ask
        t=T.build_trainer("Hapu",TYPE,1,160,TEAM)
        result=T.trainer_battle(:hapu,t,owner:proc { owns? && state==:invited })
        return @outcome=result unless result==:won
        $PokemonGlobal.instance_variable_set(FIELD,:won)
      end
      return @outcome=:missing_catalog unless GameData::Item.exists?(CRYSTAL) && GameData::Item.get(CRYSTAL).has_flag?("ZCrystal")
      return @outcome=:bag_full unless $bag.has?(CRYSTAL) || ($bag.can_add?(CRYSTAL,1) && pbReceiveItem(CRYSTAL,1))
      $PokemonGlobal.instance_variable_set(FIELD,:complete)
      say("Hapu: Com o Groundium Z e o selo de Poni, seu Desafio das Ilhas está concluído.")
      say("Hapu: Vá para a escadaria ao norte de Tapu Village para chegar à Liga no Monte Lanakila.")
      @outcome=:groundium_and_stamp
    end
  end
end
