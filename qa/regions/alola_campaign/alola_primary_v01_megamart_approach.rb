# frozen_string_literal: true
require_relative "alola_primary_v01_aether_house_skull"

module BlueAlolaV01MegamartApproach
  P=BlueAlolaV01AetherHouseSkull
  X=P::X
  L=P::L
  A=P::A
  INV=P::INV
  FIELD=:@blue_alola_v01_megamart_approach
  PORTS={
    into_route:[6007,[78,42],6,[33,39],[33,38],2,"Alola V01: Tapu Village para Rota 14",[0,6023,18,1,2,0]],
    out_route:[6023,[48,29],1,[18,0],[18,1],8,"Alola V01: Rota 14 para Tapu Village",[0,6007,33,38,8,0]],
    into_mart:[6023,[48,29],2,[36,7],[36,8],8,"Alola V01: Rota 14 para o Megamart",[0,6066,28,43,8,0]],
    out_mart:[6066,[58,45],1,[28,44],[28,43],2,"Alola V01: Megamart para a Rota 14",[0,6023,36,8,2,0]],
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ready?
      P.route14_ready? && [6023,6066].all? { |i| File.file?("Data/Map#{i}.rxdata") } && !$PokemonGlobal.surfing
    end
    def instructed?; ready? && $PokemonGlobal.instance_variable_get(FIELD)==true; end
    def port?(key)
      return false unless ready? && (![:into_mart,:out_mart].include?(key) || instructed?)
      *args,dst=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01MegamartApproach.#{key}?"],dst,[],[]])
    end
    def into_route?; port?(:into_route); end
    def out_route?; port?(:out_route); end
    def into_mart?; port?(:into_mart); end
    def out_mart?; port?(:out_mart); end

    def acerola
      @outcome=:blocked
      return unless ready?
      e=X.actor(6023,[48,29],3,[18,3],[18,2],2,"Alola V01: Acerola orienta a prova")
      return unless e && e.character_name=="NPC 28" && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01MegamartApproach.acerola"],[]])
      return @outcome=:already_instructed if instructed?
      say("Acerola: Lá dentro, use o Poké Finder para fotografar os Pokémon fantasma. As esteiras em movimento podem dar pistas.")
      say("Acerola: Siga pela praia e suba as escadas até o antigo Megamart. Vou esperar aqui.")
      $PokemonGlobal.instance_variable_set(FIELD,true)
      @outcome=:instructed
    end
    def door
      @outcome=:blocked
      return unless instructed?
      e=X.actor(6066,[58,45],2,[28,17],[28,18],8,"Alola V01: Porta do Megamart")
      return unless e && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01MegamartApproach.door"],[]])
      say("A entrada do antigo Megamart está fechada.")
      @outcome=:sealed
    end
  end
end
