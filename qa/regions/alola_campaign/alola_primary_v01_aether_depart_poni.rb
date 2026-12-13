# frozen_string_literal: true
require_relative "alola_primary_v01_aether_lusamine"
module BlueAlolaV01AetherDepartPoni
  Q=BlueAlolaV01AetherLusamine
  X=Q::X
  L=Q::L
  A=Q::A
  INV=Q::M::B::G::INV
  FIELD=:@blue_alola_v01_aether_poni_departure
  ENTER=:blue_alola_v01_aether_poni_departure_enter
  MASTER=:MASTERBALL
  ORDER=[:rested,:guided,:sailed,:lillie,:mina].freeze
  ACTORS={
    gladion:[6091,[52,43],10,[26,15],[26,16],8,"Gladion após resgatar Nebby","AlolaV01SkullGrunt"],
    ferry:[6088,[37,23],13,[32,19],[31,19],6,"Barqueiro de Poni no cais","NPC_USUM_Aether_Foundation_Employee_Woman"],
    return_ferry:[6009,[52,43],1,[17,39],[16,39],6,"Barqueiro para voltar a Aether","NPC_USUM_Aether_Foundation_Employee_Woman"],
    lillie:[6009,[52,43],2,[26,26],[26,27],8,"Lillie em Seafolk Village","AlolaV01LillieKanto"],
    mina:[6009,[52,43],3,[22,25],[22,26],8,"Mina indica a casa de Hapu","AlolaV01MomKanto"],
  }.freeze
  class << self
    attr_reader :outcome
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end
    def state
      return nil unless Q.poniready?
      n=$PokemonGlobal.instance_variable_get(FIELD) || []
      return nil unless n.is_a?(Array) && n==n.uniq && (n-ORDER-[:gift]).empty?
      k=n.select { |v| ORDER.include?(v) }
      n if k==ORDER.take(k.size) && (!n.include?(:gift) || n.include?(:guided))
    end
    def passed?(k); state && state.include?(k); end
    def guided?; passed?(:guided); end
    def begun?; passed?(:sailed); end
    def wilds_ready?; passed?(:mina); end
    def record(k)
      n=state
      $PokemonGlobal.instance_variable_set(FIELD,n+[k])
      reveal
    end
    def owns?(tag)
      *args,label,art=ACTORS.fetch(tag)
      e=X.actor(*args,"Alola V01: "+label)
      e && e.character_name==art && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01AetherDepartPoni.#{tag}"],[]])
    end
    def reveal
      return unless state && $game_map
      case $game_map.map_id
      when 6091
        return unless $game_map.events[10]
        $game_self_switches[[6091,10,"B"]]=passed?(:rested)==true
      when 6088
        return unless $game_map.events[13]
        $game_self_switches[[6088,13,"B"]]=guided? == true
      else
        return
      end
      $game_map.need_refresh=true
    end
    def rest
      return :blocked unless state && !passed?(:rested) && Q.owns?(:lillie)
      return :declined unless ask("Descansar na mansão até o amanhecer?")
      say("Lillie: Descansamos aqui esta noite. Amanhã, Gladion estará nos jardins.")
      pbFadeOutIn { record(:rested) }
      :rested
    end
    def gladion
      @outcome=:blocked
      return unless passed?(:rested) && owns?(:gladion)
      unless guided?
        say("Gladion: Vim agradecer pelo que você fez pela minha irmã. O barco para Poni está nas docas.")
        record(:guided)
      end
      return @outcome=:already_awarded if passed?(:gift)
      return @outcome=:missing_catalog unless GameData::Item.exists?(MASTER)
      old=INV.inventory
      unless $bag.can_add?(MASTER,1) && pbReceiveItem(MASTER,1)
        A.need(INV.inventory==old,"full bag lost the single Master Ball")
        say("Gladion: Guardo a Master Ball até você ter espaço na bolsa. Isso não impede sua viagem.")
        return @outcome=:bag_full
      end
      A.need(INV.inventory==old.merge(MASTER=>old.fetch(MASTER,0)+1),"Gladion duplicated the Master Ball")
      record(:gift)
      @outcome=:awarded
    end
    def transfer(mid,x,y,face)
      pbFadeOutIn do
        $game_temp.player_new_map_id=mid
        $game_temp.player_new_x=x
        $game_temp.player_new_y=y
        $game_temp.player_new_direction=face
        $scene.transfer_player
        reveal
        $game_map.autoplay
        $game_map.refresh
      end
      A.need(A.position==[mid,x,y],"Poni ferry missed its actual dock")
    end
    def able_to_board?(tag)
      owns?(tag) && !$PokemonGlobal.surfing && !$game_temp.player_transferring && $scene.is_a?(Scene_Map)
    end
    def ferry
      @outcome=:blocked
      return unless guided? && File.file?("Data/Map6009.rxdata") && able_to_board?(:ferry)
      return @outcome=:declined unless ask("Embarcar para Seafolk Village, na ilha de Poni?")
      return unless guided? && able_to_board?(:ferry)
      record(:sailed) unless begun?
      transfer(6009,16,39,8)
      @outcome=:sailed
    end
    def return_ferry
      @outcome=:blocked
      return unless begun? && File.file?("Data/Map6088.rxdata") && able_to_board?(:return_ferry)
      return @outcome=:declined unless ask("Voltar para o Paraíso Aether?")
      return unless begun? && able_to_board?(:return_ferry)
      transfer(6088,31,19,8)
      @outcome=:returned
    end
    def lillie
      @outcome=:blocked
      return unless begun? && owns?(:lillie)
      return @outcome=:already_seen if passed?(:lillie)
      say("Lillie: Chegamos a Poni! Vamos procurar o kahuna. Quero ajudar Nebby com as minhas próprias mãos.")
      record(:lillie)
      @outcome=:seen
    end
    def mina
      @outcome=:blocked
      return unless passed?(:lillie) && owns?(:mina)
      return @outcome=:already_guided if passed?(:mina)
      say("Mina: Se querem encontrar Hapu, saiam pelo norte. A casa dela é a única que ainda fica de pé no caminho.")
      record(:mina)
      @outcome=:guided
    end
    def install!
      EventHandlers.add(:on_enter_map,ENTER,proc { reveal })
      reveal
      true
    end
  end
end
