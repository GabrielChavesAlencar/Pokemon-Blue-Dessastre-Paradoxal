# frozen_string_literal: true
require_relative "alola_primary_v01_poni_berry_piles"
module BlueAlolaV01AncientPoniPath
  P=BlueAlolaV01PoniWilds
  X=P::X
  L=P::L
  A=P::A
  FIELD=:@blue_alola_v01_ancient_poni_hapu
  PORTS={
    into_path:[6074,17,[50,41],[49,41],6,"Poni Wilds para Ancient Poni Path",[0,6075,2,31,6,0]],
    back_to_wilds:[6075,1,[1,31],[2,31],4,"Ancient Poni Path para Poni Wilds",[0,6074,49,41,4,0]],
  }.freeze
  ACTORS={
    hapu:[2,[17,20],[17,21],"Hapu diante da sua casa","NPC_USUM_HAPU"],
    mudsdale:[3,[14,20],[14,21],"Mudsdale de Hapu","Followers/MUDSDALE"],
    grandma:[4,[15,21],[15,22],"Avó de Hapu em Ancient Poni Path","AlolaV01MomKanto"],
  }.freeze
  class << self
    attr_reader :outcome
    def say(text); pbMessage(text.dup); end
    def ready?; P.ready? && File.file?("Data/Map6075.rxdata"); end
    def state
      return nil unless ready?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if [0,1,2].include?(n)
    end
    def coast_ready?; state==2; end
    def cross?(key)
      return false unless ready? && !$PokemonGlobal.surfing
      mid,i,xy,at,face,label,dest=PORTS.fetch(key)
      e=X.actor(mid,[52,43],i,xy,at,face,"Alola V01: "+label)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01AncientPoniPath.cross?(:#{key})"],dest,[],[]])
    end
    def owns?(key)
      i,xy,st,label,art=ACTORS.fetch(key)
      e=X.actor(6075,[52,43],i,xy,st,8,"Alola V01: "+label)
      e && e.character_name==art &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AncientPoniPath.#{key}"],[]])
    end
    def mudsdale
      say("Mudsdale bate as patas, pronto para sair com Hapu.") if state==0 && owns?(:mudsdale)
    end
    def hapu
      @outcome=:blocked
      return unless state==0 && owns?(:hapu)
      say("Lillie: Estamos procurando o kahuna de Poni. Você pode nos levar até ele?")
      say("Hapu: Poni não tem kahuna no momento. Preciso ir às Ruínas da Esperança com Mudsdale.")
      pbFadeOutIn do
        [2,3].each { |i| $game_self_switches[[6075,i,"A"]]=true }
        $PokemonGlobal.instance_variable_set(FIELD,1)
        $game_map.refresh
      end
      @outcome=:introduced
    end
    def grandma
      @outcome=:blocked
      return unless state && owns?(:grandma)
      if coast_ready?
        if defined?(BlueAlolaV01MachampShove)
          return @outcome=BlueAlolaV01MachampShove.register
        end
        return @outcome=:already_guided
      end
      return unless state==1
      say("Avó de Hapu: As Ruínas da Esperança ficam depois da costa, ao sul daqui.")
      $PokemonGlobal.instance_variable_set(FIELD,2)
      @outcome=defined?(BlueAlolaV01MachampShove) ? BlueAlolaV01MachampShove.register : :guided
    end
  end
end
