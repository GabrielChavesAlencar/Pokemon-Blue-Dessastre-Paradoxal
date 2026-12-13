# frozen_string_literal: true
require_relative "alola_primary_v01_olivia_grand_trial"
require_relative "alola_primary_v01_stoutland_search"

module BlueAlolaV01CharizardGlide
  W=BlueAlolaV01WelaTrial
  O=BlueAlolaV01OliviaGrandTrial
  P=BlueAlolaV01TaurosCharge
  J=BlueAlolaV01StoutlandSearch
  OPEN_AIR=[6000,6001,6002,6003,6004,6005,6006,6010,6011,6012,6013,6014,6015,6016,6017,6018,
            6028,6030,6033,6034,6035,6036,6041,6042,6043,6045,6046,6048,6051,6052,6053,6067,6077,6009,6080].freeze
  DEST={
    6000=>["Iki Town",[40,38],17,1],
    6001=>["Hau’oli",[86,51],84,29],
    6002=>["Heahea",[88,40],47,22],
    6003=>["Paniola Town",[44,42],26,39],
    6004=>["Royal Avenue",[68,43],1,32],
    6005=>["Konikoni",[68,69],32,67],
    6006=>["Malie City",[94,52],82,47],
    6009=>["Seafolk Village",[52,43],16,38],
    6053=>["Ruínas da Vida",[40,49],19,47]
  }.freeze

  class << self
    attr_reader :last
    def say(text); pbMessage(text.dup); end

    def eligible?
      return false if $game_map && $game_map.map_id==6077 &&
        (!defined?(BlueAlolaV01HapuCeremony) || !BlueAlolaV01HapuCeremony.witnessed?)
      return false if $game_map && $game_map.map_id==6080 &&
        (!defined?(BlueAlolaV01UltraReturn) || !BlueAlolaV01UltraReturn.rewarded?)
      $scene.is_a?(Scene_Map) && $game_map && $game_player && OPEN_AIR.include?($game_map.map_id) &&
        W.completed? && $bag.quantity(P::PAGER)>0 && !$PokemonGlobal.surfing && !$PokemonGlobal.diving &&
        !$game_temp.in_battle && !$game_temp.player_transferring && !$game_player.move_route_forcing &&
        !pbMapInterpreterRunning?
    end

    def safe_landing?(mid)
      p=DEST[mid]
      return false unless p && $PokemonGlobal.visitedMaps[mid] && File.file?("Data/Map#{mid}.rxdata") &&
        (mid!=6053 || O::P.state==4) &&
        (mid!=6009 || (defined?(BlueAlolaV01AetherDepartPoni) && BlueAlolaV01AetherDepartPoni.begun?))
      _,(w,h),x,y=p
      m=load_data("Data/Map#{mid}.rxdata")
      return false unless m && [m.width,m.height]==[w,h] && x>0 && x<w-1 && y>0 && y<h-1 &&
        m.events.values.none? { |e| [e.x,e.y]==[x,y] }
      tile=load_data("Data/Tilesets.rxdata")[m.tileset_id]
      ids=[2,1,0].map { |z| m.data[x,y,z] }.reject { |id| id==0 }
      tile && !ids.empty? && ids.all? do |id|
        tag=GameData::TerrainTag.try_get(tile.terrain_tags[id])
        tag && !tag.can_surf && !tag.ledge && (tile.passages[id]&15)==0 && tile.priorities[id]<3
      end
    rescue TypeError,Errno::ENOENT,NoMethodError,IndexError,ArgumentError
      false
    end

    def available
      return [] unless eligible?
      DEST.keys.select { |i| i!=$game_map.map_id && safe_landing?(i) }
    end

    def index(prompt,labels)
      n=pbMessage(prompt,labels+["Cancelar"],-1)
      n if n.is_a?(Integer) && n>=0 && n<labels.length
    end

    def open_pager
      return false unless eligible?
      local=if J.ranch?
        [:stoutland]
      elsif P.eligible?
        [:tauros]
      else
        []
      end
      if local.any?
        labels=local.map { |k| k==:stoutland ? "Stoutland" : "Tauros" }+["Charizard Glide"]
        pick=index("Qual montaria você quer chamar?",labels)
        return false if pick.nil?
        return J.use_pager if local[pick]==:stoutland
        return P.use_pager if local[pick]==:tauros
      end
      rides=available
      if rides.empty?
        say("Nenhum destino de voo visitado está disponível daqui.")
        return false
      end
      pick=index("Charizard Glide: escolha um local visitado.",rides.map { |i| DEST[i][0] })
      return false if pick.nil?
      fly(rides.fetch(pick))
    end

    def fly(mid)
      return false unless available.include?(mid) && $game_temp.fly_destination.nil? &&
        GameData::Species.exists?(:CHARIZARD) && GameData::Move.exists?(:FLY)
      _,_,x,y=DEST.fetch(mid)
      before=$stats.fly_count
      guest=Pokemon.new(:CHARIZARD,1)
      coords=[mid,x,y]
      say("Charizard veio buscar você.")
      P.dismount! if P.mounted?
      $game_temp.fly_destination=coords
      armed=true
      done=pbFlyToNewLocation(guest,:FLY)
      unless done && BlueAlolaFirstHauPrimary.position==coords && $stats.fly_count==before+1
        raise "Charizard flight did not land at the registered Alola site"
      end
      @last=coords.freeze
      true
    ensure
      $game_temp.fly_destination=nil if armed && $game_temp
    end
  end
end
