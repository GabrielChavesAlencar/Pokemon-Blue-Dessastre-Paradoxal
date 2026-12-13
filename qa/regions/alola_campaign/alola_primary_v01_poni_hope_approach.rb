# frozen_string_literal: true
require_relative "alola_primary_v01_machamp_shove"
module BlueAlolaV01PoniHopeApproach
  M=BlueAlolaV01MachampShove
  X=M::P::X
  L=M::P::L
  A=M::A
  FIELD=:@blue_alola_v01_hope_exterior_lillie
  PORTS={
    into_coast:[6075,5,[27,41],[27,40],2,"Ancient Poni Path para Breaker Coast",[0,6076,22,8,2,0]],
    back_to_path:[6076,1,[22,7],[22,8],8,"Breaker Coast para Ancient Poni Path",[0,6075,27,40,8,0]],
    into_ruins:[6076,2,[50,15],[49,15],6,"Breaker Coast para Ruínas da Esperança",[0,6077,2,21,6,0]],
    back_to_coast:[6077,1,[1,21],[2,21],4,"Ruínas da Esperança para Breaker Coast",[0,6076,49,15,4,0]],
  }.freeze
  ACTORS={
    lillie:[2,[28,24],[28,25],"Lillie espera nas Ruínas da Esperança","AlolaV01LillieKanto"],
    mudsdale:[3,[27,24],[27,25],"Mudsdale na entrada das ruínas","Followers/MUDSDALE"],
  }.freeze
  class << self
    attr_reader :outcome
    def say(text); pbMessage(text.dup); end
    def ready?
      M.licensed? && [6075,6076,6077].all? { |i| File.file?("Data/Map#{i}.rxdata") }
    end
    def cross?(key)
      return false unless ready? && !$PokemonGlobal.surfing
      mid,i,xy,at,dir,label,dest=PORTS.fetch(key)
      e=X.actor(mid,[52,43],i,xy,at,dir,"Alola V01: "+label)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01PoniHopeApproach.cross?(:#{key})"],dest,[],[]])
    end
    def owns?(key)
      i,xy,at,label,sprite=ACTORS.fetch(key)
      e=X.actor(6077,[52,43],i,xy,at,8,"Alola V01: "+label)
      e && e.character_name==sprite && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01PoniHopeApproach.#{key}"],[]])
    end
    def briefed?; ready? && $PokemonGlobal.instance_variable_get(FIELD)==true; end
    def lillie
      @outcome=:blocked
      return unless ready? && owns?(:lillie)
      return @outcome=:already_briefed if briefed?
      say("Lillie: Mudsdale está esperando aqui. Hapu entrou nas ruínas. Vamos encontrá-la.")
      $PokemonGlobal.instance_variable_set(FIELD,true)
      @outcome=:briefed
    end
    def mudsdale
      say("Mudsdale aguarda junto à entrada das ruínas.") if ready? && owns?(:mudsdale)
    end
  end
end
