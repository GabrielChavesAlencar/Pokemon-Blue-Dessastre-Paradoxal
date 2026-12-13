# frozen_string_literal: true
require_relative "alola_primary_v01_vast_poni_caves"
require_relative "alola_primary_v01_machamp_shove"
module BlueAlolaV01VastPoniThird
  C=BlueAlolaV01VastPoniCaves
  M=BlueAlolaV01MachampShove
  X=C::X
  L=C::L
  A=C::A
  FIELD=:@blue_alola_v01_vast_poni_third
  ENTER=:blue_alola_v01_vast_poni_third_enter
  SHAPE=[44,34].freeze
  ROCK=[[23,19],[23,18],[23,17]].freeze
  PORTS={
    enter:[6079,[52,43],9,[36,28],[36,29],8,"Patamar para terceira galeria",[0,6110,9,30,8,0]],
    back:[6110,SHAPE,1,[9,31],[9,30],2,"Terceira galeria para patamar",[0,6079,36,29,2,0]],
    ladder_up:[6110,SHAPE,2,[25,17],[25,18],8,"Escada inferior da terceira galeria",[0,6110,23,11,8,0]],
    ladder_down:[6110,SHAPE,3,[23,12],[23,11],2,"Escada superior da terceira galeria",[0,6110,25,18,2,0]],
    exit:[6110,SHAPE,4,[29,8],[29,9],8,"Terceira galeria para vale final",[0,6079,39,16,2,0]],
    reenter:[6079,[52,43],10,[39,15],[39,16],8,"Vale final para terceira galeria",[0,6110,29,9,2,0]],
  }.freeze
  MIN={enter:0,back:0,ladder_up:2,ladder_down:2,exit:2,reenter:3}.freeze
  class << self
    def ready?; C.galleries_cleared? && M.licensed? && File.file?("Data/Map6110.rxdata"); end
    def zone?
      ready? && $game_map && $game_map.map_id==6110 && [$game_map.width,$game_map.height]==SHAPE
    end
    def state
      return nil unless ready?
      n=$PokemonGlobal.instance_variable_get(FIELD) || 0
      n if [0,1,2,3].include?(n)
    end
    def cleared?; state==3; end
    def cross?(key)
      n=state
      return false unless n && n>=MIN.fetch(key) && !$PokemonGlobal.surfing
      *args,label,dest=PORTS.fetch(key)
      e=X.actor(*args,"Alola V01: "+label)
      return false unless e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01VastPoniThird.cross?(:#{key})"],dest,[],[]])
      $PokemonGlobal.instance_variable_set(FIELD,3) if key==:exit && n==2
      true
    end
    def rock
      return nil unless zone?
      e=$game_map.events[5]
      e if e && e.character_name=="Object boulder" && e.name=="Alola V01: Bloco de Machamp da terceira galeria" &&
        !e.through && ROCK.include?([e.x,e.y]) && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01VastPoniThird.hint"],[]])
    end
    def hint
      pbMessage("Machamp pode empurrar o bloco duas casas ao norte para deixar a escada livre.") if rock
    end
    def sync
      n=state
      return unless zone? && n
      e=rock
      A.need(e,"canyon third rock ownership lost")
      xy=ROCK[[n,2].min]
      e.moveto(*xy) unless [e.x,e.y]==xy
    end
    def push(dir)
      n=state
      return false unless zone? && n && n<2 && M.mounted? && dir==8
      e=rock; now=ROCK[n]; dest=ROCK[n+1]
      return false unless e && [e.x,e.y]==now && [$game_player.x,$game_player.y-1]==now &&
        $game_map.events.values.none? { |other| !other.equal?(e) && !other.through && [other.x,other.y]==dest }
      e.moveto(*dest)
      A.need([e.x,e.y]==dest,"canyon block did not move exactly one square")
      $PokemonGlobal.instance_variable_set(FIELD,n+1)
      true
    end
    def install!
      return false unless M.install!
      EventHandlers.add(:on_enter_map,ENTER,proc { sync })
      sync
      true
    end
  end
end
