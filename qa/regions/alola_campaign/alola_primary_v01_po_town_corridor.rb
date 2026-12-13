# frozen_string_literal: true
require_relative "alola_primary_v01_sharpedo"
module BlueAlolaV01PoTownCorridor
  S=BlueAlolaV01SharpedoJet
  P=S::P
  X=S::X
  L=S::L
  A=S::A
  INV=P::T::INV
  FIELD=:@blue_alola_v01_faba_ulaula_meadow
  STEP=:blue_alola_v01_faba_meadow_step
  PORTS={
    into_meadow:[6025,[44,27],2,[11,0],[11,1],8,"Alola V01: Rota 16 para o prado de Ula'ula",[0,6068,16,41,8,0]],
    out_meadow:[6068,[52,43],1,[16,42],[16,41],2,"Alola V01: Prado de Ula'ula para Rota 16",[0,6025,11,1,2,0]],
    into_seventeen:[6068,[52,43],2,[21,8],[21,9],8,"Alola V01: Prado de Ula'ula para Rota 17",[0,6026,2,35,8,0]],
    out_seventeen:[6026,[48,38],1,[2,36],[2,35],2,"Alola V01: Rota 17 para prado de Ula'ula",[0,6068,21,9,2,0]],
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ready?
      S.crossing_done? && P.po_asked? && [6068,6026].all? { |m| File.file?("Data/Map#{m}.rxdata") } && !$PokemonGlobal.surfing
    end
    def faba_seen?; ready? && $PokemonGlobal.instance_variable_get(FIELD)==true; end
    def port?(key)
      return false unless ready? && (![:into_seventeen,:out_seventeen].include?(key) || faba_seen?)
      *args,dst=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01PoTownCorridor.#{key}?"],dst,[],[]])
    end
    def into_meadow?; port?(:into_meadow); end
    def out_meadow?; port?(:out_meadow); end
    def into_seventeen?; port?(:into_seventeen); end
    def out_seventeen?; port?(:out_seventeen); end

    def real_faba
      m=$game_map
      return nil unless m && m.map_id==6068 && [m.width,m.height]==[52,43]
      e=m.events[3]
      e if e && [e.x,e.y,e.name,e.character_name,e.trigger]==
        [17,36,"Alola V01: Faba no prado de Ula'ula","NPC_USUM_Aether_Foundation_Employee_Man",0] &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01PoTownCorridor.faba"],[]])
    end
    def warn_of_skull
      return :blocked unless ready? && real_faba
      return :already_warned if faba_seen?
      say("Faba: Vai a Po Town? A Team Skull tomou a cidade. Não subestime os recrutas.")
      say("Faba: Siga o caminho para o norte. O portão fica na Rota 17.")
      $PokemonGlobal.instance_variable_set(FIELD,true)
      :warned
    end
    def approach
      return unless ready? && !faba_seen? && $game_player && real_faba &&
        (15..20).cover?($game_player.x) && (36..40).cover?($game_player.y) &&
        !$game_temp.player_transferring && !pbMapInterpreterRunning?
      @outcome=warn_of_skull
    end
    def faba
      e=X.actor(6068,[52,43],3,[17,36],[17,37],8,"Alola V01: Faba no prado de Ula'ula")
      @outcome=e && e.equal?(real_faba) ? warn_of_skull : :blocked
    end
    def gate
      @outcome=:blocked
      return unless faba_seen?
      e=X.actor(6026,[48,38],2,[25,5],[25,6],8,"Alola V01: Portão fechado de Po Town")
      return unless e && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01PoTownCorridor.gate"],[]])
      say("O portão de Po Town está trancado. Recrutas costumam vigiá-lo.")
      @outcome=:sealed
    end
    def police
      @outcome=:blocked
      return unless faba_seen?
      e=X.actor(6026,[48,38],3,[8,29],[8,30],8,"Alola V01: Posto da Rota 17")
      return unless e && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01PoTownCorridor.police"],[]])
      say("Posto da Rota 17. Você ouve alguns Meowth lá dentro.")
      @outcome=:station
    end
    def install!
      return false unless S.install!
      EventHandlers.add(:on_player_step_taken_can_transfer,STEP,proc { |handled| approach unless handled[0] })
      true
    end
  end
end
