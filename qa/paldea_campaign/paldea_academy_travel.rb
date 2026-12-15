# Local Academy itinerary. No save data is written by the travel desk.
module PaldeaAcademyTravel
  O=PaldeaAcademyOrientation
  MAP=O::MAP
  DESK="Paldea: Academy travel terminal [QA]".freeze
  FRONT=[21,10].freeze
  NAMES={
    homeroom:"Sala 1-A",staff:"Sala dos professores",cafeteria:"Cantina",
    director:"Gabinete do diretor",dorm:"Dormitório"
  }.freeze
  LANDINGS={
    homeroom:[56,16].freeze,staff:[77,40].freeze,cafeteria:[88,17].freeze,
    director:[16,42].freeze,dorm:[47,38].freeze
  }.freeze
  def self.label(phase)
    NAMES.key?(phase) ? "Paldea: Academy return from #{phase} [QA]" : nil
  end

  def self.at?(player,xy)
    player && xy && player.x==xy[0] && player.y==xy[1]
  end

  def self.options(global)
    NAMES.keys.select { |phase| O.eligible?(global,phase) }
  end

  def self.choose(global:,map:,event:,id:,player:,pick:)
    return nil unless map && map.map_id==MAP && O::F.owner?(map,event,id,DESK) && at?(player,FRONT)
    list=options(global)
    return nil if list.empty?
    pos=pick.call(list.map { |phase| NAMES.fetch(phase) }+["Voltar"])
    return nil unless pos.is_a?(Integer) && pos>=0 && pos<list.length
    phase=list[pos]
    O.eligible?(global,phase) ? phase : nil
  end

  def self.can_return?(map,event,id,player,phase)
    map && map.map_id==MAP && O::F.owner?(map,event,id,label(phase)) && at?(player,LANDINGS[phase])
  end

  def self.on_choose(id,event)
    choose(global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$game_player,
      pick:->(entries) { pbMessage("Selecione uma sala da Academia.",entries,entries.length) })
  end

  def self.on_return?(id,event,phase)
    can_return?($game_map,event,id,$game_player,phase)
  end
end
