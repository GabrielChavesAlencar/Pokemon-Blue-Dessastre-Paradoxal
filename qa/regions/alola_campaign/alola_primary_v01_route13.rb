# frozen_string_literal: true
require_relative "alola_primary_v01_mudsdale"

module BlueAlolaV01Route13
  T=BlueAlolaV01MudsdaleTrail
  X=T::X
  L=T::L
  A=T::A
  INV=T::E::INV
  MAP=6022
  FIELD=:@blue_alola_v01_route13_cosmog
  STEP=:blue_alola_v01_route13_cosmog_step
  STATES=[:new,:warned,:given].freeze
  GIFT=:MAXPOTION
  PORTS={
    into_thirteen:[6021,[43,53],3,[10,48],[10,47],2,"Alola V01: Rota 12 para Rota 13",[0,6022,44,10,4,0]],
    out_thirteen:[6022,[46,33],1,[45,10],[44,10],6,"Alola V01: Rota 13 para Rota 12",[0,6021,10,47,8,0]],
  }.freeze
  ACTORS={
    hau:[2,[42,9],[42,10],8,"Hau no oásis","NPC_USUM_Hau"],
    gladion:[3,[41,10],[41,11],8,"Gladion alerta sobre Cosmog","AlolaV01SkullGrunt"],
    desert:[4,[16,1],[16,2],8,"Guia da entrada do deserto","NPC 01"],
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ready?; T.licensed? && File.file?("Data/Map#{MAP}.rxdata"); end
    def state
      return nil unless ready?
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=:new if n.nil?
      n if STATES.include?(n)
    end
    def warned?; [:warned,:given].include?(state); end
    def set(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def owns_map?
      $game_map && $game_map.map_id==MAP && [$game_map.width,$game_map.height]==[46,33]
    end
    def port?(key)
      return false unless state
      *args,dst=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01Route13.#{key}?"],dst,[],[]])
    end
    def into_thirteen?; port?(:into_thirteen); end
    def out_thirteen?; port?(:out_thirteen); end

    def live_actor(key)
      return nil unless owns_map?
      i,xy,_,_,name,sprite=ACTORS.fetch(key)
      a=$game_map.events[i]
      return nil unless a && [a.x,a.y]==xy && a.name=="Alola V01: "+name && a.character_name==sprite &&
        a.trigger==0 && L.exact_commands?(a.list,[355,0],[["BlueAlolaV01Route13.#{key}"],[]])
      a
    end
    def owns_actor?(key)
      i,xy,at,d,name,*_=ACTORS.fetch(key)
      e=X.actor(MAP,[46,33],i,xy,at,d,"Alola V01: "+name)
      e && e.equal?(live_actor(key))
    end

    def give
      return :already_given if state==:given
      return :blocked unless state==:warned && GameData::Item.exists?(GIFT)
      old=INV.inventory
      unless $bag.can_add?(GIFT,1) && $bag.add(GIFT,1)
        A.need(old==INV.inventory,"full bag changed Route 13 inventory")
        say("Hau: Guardo a Poção Máxima até você liberar espaço.")
        return :bag_full
      end
      A.need(INV.inventory==old.merge(GIFT=>old.fetch(GIFT,0)+1),"Hau gave the wrong Route 13 item")
      set(:given)
      say("Hau: Tome esta Poção Máxima. A gente se vê em Tapu Village!")
      :given
    end

    def warn
      return :blocked unless state==:new && live_actor(:gladion) && live_actor(:hau)
      say("Gladion: Se a Team Skull descobrir o que Cosmog consegue fazer, vão atrás dele.")
      say("Gladion: Vocês têm de proteger Cosmog. Não deixem que o levem.")
      say("Hau: Vamos avisar Lillie. O caminho para Tapu Village continua para o oeste.")
      set(:warned)
      $game_self_switches[[MAP,3,"A"]]=true
      $game_map.need_refresh=true
      give
    end

    def early_step
      return unless owns_map? && state==:new && $game_player && $scene.is_a?(Scene_Map) &&
        $game_player.x>=42 && (8..12).cover?($game_player.y) &&
        !$game_temp.player_transferring && !pbMapInterpreterRunning?
      @outcome=warn
    end

    def hau
      @outcome=:blocked
      return unless state && owns_actor?(:hau)
      @outcome=(state==:new ? warn : give)
    end
    def gladion
      @outcome=:blocked
      return unless state==:new && owns_actor?(:gladion)
      @outcome=warn
    end
    def desert
      @outcome=:blocked
      return unless warned? && owns_actor?(:desert)
      say("Guia: A passagem de Haina fica fechada até terminar a prova de Acerola.")
      @outcome=:sealed
    end

    def install!
      return false unless T.install!
      EventHandlers.add(:on_player_step_taken_can_transfer,STEP,proc { |handled| early_step unless handled[0] })
      true
    end
  end
end
