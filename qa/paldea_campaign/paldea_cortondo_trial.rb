# Native adapter for the Cortondo court; no badge or Leader state belongs here.
module PaldeaCortondoTrial
  O=PaldeaCortondoOlive
  MAP=O::MAP
  FIELD_OUT=[47,16].freeze
  FIELD_IN=[47,14].freeze
  RECEPTION_IN=[90,19].freeze
  RECEPTION_OUT=[40,25].freeze
  DOORS={inside:"Paldea: Cortondo reception entrance [QA]",
         outside:"Paldea: Cortondo reception exit [QA]"}.freeze
  MOVES={2=>:move_down,4=>:move_left,6=>:move_right,8=>:move_up}.freeze
  def self.door?(id,event,to)
    $game_map&.map_id==MAP && O::F.owner?($game_map,event,id,DOORS.fetch(to)) &&
      O.event_is_adjacent?($game_player,event) &&
      O.pos($game_player)==(to==:inside ? RECEPTION_OUT : RECEPTION_IN)
  end

  def self.context(id,event)
    {global:$PokemonGlobal,map:$game_map,event:event,id:id,player:$game_player}
  end

  def self.desk(id,event)
    result=O.register(**context(id,event))
    case result
    when :registered
      pbMessage("Recepção: Inscrição feita! Vá ao campo e empurre a azeitona até a cesta.")
    when :briefing_required
      pbMessage("Recepção: Conclua a apresentação da Caça ao Tesouro primeiro.")
    when :already_registered
      if O.passed?($PokemonGlobal)
        pbMessage("Recepção: Você concluiu o Desafio da Azeitona!")
      else
        pbMessage("Recepção: Sua inscrição está feita. O campo fica do lado de fora.")
      end
    end
  end

  def self.field(id,event,to)
    return false unless O.owner?($game_map,event,id,"attendant") && O.event_is_adjacent?($game_player,event)
    if to==:outside
      return O.pos($game_player)==FIELD_IN
    end
    return false unless to==:inside && O.pos($game_player)==FIELD_OUT
    result=O.begin_or_resume(**context(id,event))
    case result
    when :desk_required,:briefing_required
      pbMessage("Procure a recepção do ginásio para se inscrever primeiro.")
      false
    when :started
      pbMessage("Empurre a azeitona até a cesta. Você pode contorná-la se precisar mudar a direção.")
      true
    when :resume,:finished
      true
    else false
    end
  end

  def self.push(id,event)
    result=O.push(**context(id,event),
      legal:->(obj,d,_target) { !obj.moving? && !obj.through && obj.can_move_in_direction?(d,true) },
      step:->(obj,d) { obj.public_send(MOVES.fetch(d)) })
    pbMessage("Você concluiu o Desafio da Azeitona!") if result==:passed
    result
  end

  # The baked artwork is never rewritten. Cover just its static olive pixels
  # in the disposable renderer and display the native character in their place.
  module Raster
    def initialize(*args,&block)
      super
      return unless @map.map_id==MAP && @paldea_approved_chunks
      olive=@map.events.values.find { |e| e.name==O::TABLE.fetch("olive") }
      return unless olive && O.owner?(@map,olive,olive.id,"olive")
      target=O.state($PokemonGlobal)&.fetch("xy") || O::START
      olive.moveto(*target) if O.pos(olive)!=target
      rect=Rect.new(0,0,64,64)
      patch=Bitmap.new("Graphics/Pictures/PaldeaQACortondoOliveMask.png")
      begin
        offsets=[40*32,13*32]
        matches=@paldea_approved_chunks.select do |sprite,x,y|
          offsets[0]>=x && offsets[1]>=y && offsets[0]+64<=x+sprite.bitmap.width &&
            offsets[1]+64<=y+sprite.bitmap.height
        end
        raise "Olive mask does not fit the original raster page" unless matches.length==1
        sprite,x,y=matches.first
        sprite.bitmap.blt(offsets[0]-x,offsets[1]-y,patch,rect)
      ensure
        patch.dispose
      end
    end
  end
end

Spriteset_Map.prepend(PaldeaCortondoTrial::Raster) unless Spriteset_Map.ancestors.include?(PaldeaCortondoTrial::Raster)
