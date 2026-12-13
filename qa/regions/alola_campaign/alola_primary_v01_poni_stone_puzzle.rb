# frozen_string_literal: true
require_relative "alola_primary_v01_poni_hope_approach"
module BlueAlolaV01PoniStonePuzzle
  H=BlueAlolaV01PoniHopeApproach
  R=H::M
  X=H::X
  L=H::L
  A=H::A
  MID=6108
  SHAPE=[39,28].freeze
  FIELD=:@blue_alola_v01_hope_stone_puzzle
  ENTER=:blue_alola_v01_hope_stone_enter
  RAILS={
    a:[4,[[9,15],[9,14],[9,13],[9,12],[9,11]]],
    b:[5,[[10,12],[11,12],[11,11],[11,10]]],
  }.freeze
  PORTS={
    into_shrine:[6077,[52,43],4,[28,11],[28,12],8,"Exterior para santuário da Esperança",[0,6108,9,25,8,0]],
    back_to_exterior:[MID,SHAPE,1,[9,26],[9,25],2,"Santuário para exterior da Esperança",[0,6077,28,12,2,0]],
    into_altar:[MID,SHAPE,2,[9,3],[9,4],8,"Puzzle para altar de Hapu",[0,6108,29,13,8,0]],
    back_to_puzzle:[MID,SHAPE,3,[29,14],[29,13],2,"Altar de Hapu para puzzle",[0,6108,9,4,2,0]],
  }.freeze
  DELTA={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  class << self
    def ready?; H.briefed? && File.file?("Data/Map6108.rxdata"); end
    def chamber?; ready? && $game_map && $game_map.map_id==MID && [$game_map.width,$game_map.height]==SHAPE; end
    def state
      return nil unless ready?
      v=$PokemonGlobal.instance_variable_get(FIELD) || [0,0]
      return nil unless v.is_a?(Array) && v.size==2 && v.all? { |x| x.is_a?(Integer) }
      v if (0..4).include?(v[0]) && (0..3).include?(v[1]) && (v[1]==0 || v[0]==4)
    end
    def solved?; state==[4,3]; end
    def cross?(key)
      return false unless ready? && !$PokemonGlobal.surfing
      return false if [:into_altar,:back_to_puzzle].include?(key) && !solved?
      *params,label,dest=PORTS.fetch(key)
      e=X.actor(*params,"Alola V01: "+label)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01PoniStonePuzzle.cross?(:#{key})"],dest,[],[]])
    end
    def event(k)
      return nil unless chamber?
      id,rail=RAILS.fetch(k)
      e=$game_map.events[id]
      return nil unless e && e.name=="Alola V01: Pedra #{k.to_s.upcase} de Machamp" && rail.include?([e.x,e.y])
      if k==:b && solved?
        return nil unless e.character_name.empty? && e.through
      else
        return nil unless e.character_name=="Object boulder" && !e.through &&
          L.exact_commands?(e.list,[355,0],[["BlueAlolaV01PoniStonePuzzle.hint(:#{k})"],[]])
      end
      e
    end
    def sync
      s=state
      return unless chamber? && s
      $game_self_switches[[MID,5,"A"]]=(s[1]==3)
      $game_map.refresh
      RAILS.each_with_index do |(key,(_,r)),i|
        e=event(key)
        A.need(e,"Hope stone not authenticated after entering or reopening")
        x,y=r.fetch(s[i])
        e.moveto(x,y) unless [e.x,e.y]==[x,y]
      end
    end
    def push(direction)
      return false unless chamber? && R.mounted? && DELTA.key?(direction)
      s=state
      return false unless s
      dx,dy=DELTA.fetch(direction)
      current=[$game_player.x+dx,$game_player.y+dy]
      RAILS.each_with_index do |(k,(_,rail)),i|
        n=s[i]
        next if n>=rail.length-1 || (i==1 && s[0]<4)
        e=event(k)
        next unless e && rail[n]==current && [e.x,e.y]==current
        next_at=[e.x+dx,e.y+dy]
        return false unless next_at==rail[n+1] &&
          $game_map.events.values.none? { |other| !other.equal?(e) && !other.through && [other.x,other.y]==next_at }
        transaction=s.dup
        transaction[i]=n+1
        e.moveto(*next_at)
        A.need([e.x,e.y]==next_at,"Machamp did not move the physical boulder one tile")
        $PokemonGlobal.instance_variable_set(FIELD,transaction)
        if solved?
          $game_self_switches[[MID,5,"A"]]=true
          $game_map.need_refresh=true
          $game_map.refresh
        end
        return true
      end
      false
    end
    def hint(key)
      return unless event(key)
      if key==:a
        H.say("Empurre a pedra mais próxima para o norte com Machamp.")
      else
        H.say("Empurre a outra para leste. Contorne-a e empurre para o norte até o encaixe.")
      end
    end
    def install!
      return false unless R.install!
      EventHandlers.add(:on_enter_map,ENTER,proc { sync })
      sync
      true
    end
  end
end
