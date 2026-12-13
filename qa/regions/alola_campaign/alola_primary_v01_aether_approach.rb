# frozen_string_literal: true
require_relative "alola_primary_v01_tapu_village"

module BlueAlolaV01AetherApproach
  T=BlueAlolaV01TapuVillage
  X=T::X
  L=T::L
  PORTS={
    into_route:[6007,[78,42],5,[13,12],[13,13],8,"Alola V01: Tapu Village para Rota 15",[0,6024,38,38,8,0]],
    out_route:[6024,[48,48],1,[38,39],[38,38],2,"Alola V01: Rota 15 para Tapu Village",[0,6007,13,13,2,0]],
    into_yard:[6024,[48,48],2,[43,29],[43,30],8,"Alola V01: Rota 15 para Aether House",[0,6067,25,40,8,0]],
    out_yard:[6067,[50,42],1,[25,41],[25,40],2,"Alola V01: Aether House para Rota 15",[0,6024,43,30,2,0]],
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ready?
      T.recon_seen? && [6024,6067].all? { |id| File.file?("Data/Map#{id}.rxdata") } && !$PokemonGlobal.surfing
    end
    def port?(key)
      return false unless ready?
      *args,dst=PORTS.fetch(key)
      ev=X.actor(*args)
      valid=ev && ev.opacity==0 && ev.character_name.empty? &&
        L.exact_commands?(ev.list,[111,201,412,0],[[12,"BlueAlolaV01AetherApproach.#{key}?"],dst,[],[]])
      BlueAlolaV01FinalPetals.reveal if valid && key==:into_yard && defined?(BlueAlolaV01FinalPetals)
      valid
    end
    def into_route?; port?(:into_route); end
    def out_route?; port?(:out_route); end
    def into_yard?; port?(:into_yard); end
    def out_yard?; port?(:out_yard); end
    def door
      @outcome=:blocked
      return unless ready?
      portal=X.actor(6067,[50,42],2,[36,16],[36,17],8,"Alola V01: Porta frontal de Aether House")
      return unless portal && L.exact_commands?(portal.list,[355,0],[["BlueAlolaV01AetherApproach.door"],[]])
      say("A porta da Aether House está fechada.")
      @outcome=:sealed
    end
  end
end
