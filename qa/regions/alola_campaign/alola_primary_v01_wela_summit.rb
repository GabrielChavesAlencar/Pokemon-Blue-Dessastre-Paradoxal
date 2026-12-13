# frozen_string_literal: true
require_relative "alola_primary_v01_wela_corridor"

module BlueAlolaV01WelaSummit
  P=BlueAlolaV01WelaCorridor
  X=P::X
  L=P::L
  M=6046
  PORTS={
    a_up:[2,[16,40],[16,41],8,"Alola V01: Encosta para patamar A",[0,M,36,18,8,0]],
    a_down:[3,[36,17],[36,18],8,"Alola V01: Patamar para encosta A",[0,M,16,41,2,0]],
    b_up:[4,[29,14],[29,15],8,"Alola V01: Patamar para arena B",[0,M,51,12,8,0]],
    b_down:[5,[51,13],[51,12],2,"Alola V01: Arena para patamar B",[0,M,29,15,2,0]],
    c_east:[6,[7,7],[7,8],8,"Alola V01: Patamar para leste C",[0,M,49,24,8,0]],
    c_west:[7,[49,23],[49,24],8,"Alola V01: Leste para patamar C",[0,M,7,8,2,0]],
  }.freeze
  ACTORS={
    heal:[8,[31,17],[32,17],4,"Alola V01: Guia de cura de Wela","NPC_USUM_Hiker"],
    kiawe:[9,[51,9],[51,10],8,"Alola V01: Kiawe no topo","NPC_USUM_Kiawe"],
  }.freeze
  class << self
    attr_reader :outcome
    def say(text); pbMessage(text.dup); end

    def actor(*args); X.actor(M,[62,62],*args); end

    def passes?(key)
      return false unless P.invited? && P.ready? && !$PokemonGlobal.surfing
      *args,dest=PORTS.fetch(key)
      e=actor(*args)
      good=e && e.character_name.empty? && e.opacity==0 &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01WelaSummit.#{key}?"],dest,[],[]])
      BlueAlolaV01WelaPetals.reveal if good && key==:b_up && defined?(BlueAlolaV01WelaPetals)
      good
    end
    def a_up?; passes?(:a_up); end
    def a_down?; passes?(:a_down); end
    def b_up?; passes?(:b_up); end
    def b_down?; passes?(:b_down); end
    def c_east?; passes?(:c_east); end
    def c_west?; passes?(:c_west); end

    def owns?(key)
      *args,sprite=ACTORS.fetch(key)
      e=actor(*args)
      P.invited? && e && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01WelaSummit.#{key}"],[]])
    end

    def heal
      @outcome=:blocked
      return unless owns?(:heal)
      $player.heal_party
      say("Guia: Sua equipe descansou. O portão B leva ao topo, onde Kiawe está esperando.")
      @outcome=:healed
    end

    def kiawe
      @outcome=:blocked
      return unless owns?(:kiawe)
      if defined?(BlueAlolaV01WelaPetals) && BlueAlolaV01WelaPetals.active?
        return @outcome=BlueAlolaV01WelaPetals.kiawe
      end
      if defined?(BlueAlolaV01WelaTrial)
        @outcome=BlueAlolaV01WelaTrial.trial
      else
        say("Kiawe está preparando a apresentação dos Marowak.")
        @outcome=:awaiting_trial
      end
      return @outcome
    end
  end
end
