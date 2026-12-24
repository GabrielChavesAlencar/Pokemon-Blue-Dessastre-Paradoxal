
# Triple the visual scale only on the overworld Sprite_Character for the owned bosses.
module PaldeaQATitanFieldScale
  SCALE=3
  KLAWF_MATCH=1.75
  KLAWF={2=>"Paldea: Klawf at the southern cliffs [QA]",3=>"Paldea: Klawf and Arven at the den [QA]"}.freeze
  def self.for?(event,bitmap_name)
    return false unless event.is_a?(Game_Event)
    map=event.map_id
    id=event.id
    if map==8014
      return bitmap_name=="PaldeaQAKlawfTitan" && KLAWF[id]==event.name
    end
    row=PaldeaQATitanWalking::LEGENDS[map]&.[](id)
    !!(row && bitmap_name==row[5] && event.name==row[2])
  end
  module Render
    def update
      result=super
      if PaldeaQATitanFieldScale.for?(@character,@character_name)
        unless @paldea_qa_titan_zoom
          initial_x,initial_y=self.zoom_x,self.zoom_y
          @paldea_qa_titan_zoom=[initial_x,initial_y]
          factor=@character.map_id==8014 ? PaldeaQATitanFieldScale::KLAWF_MATCH : PaldeaQATitanFieldScale::SCALE
          self.zoom_x=initial_x*factor
          self.zoom_y=initial_y*factor
          Paldea02.note("TITAN_FIELD_SCALE #{@character.map_id}/#{@character.id} #{@character_name} #{initial_x},#{initial_y}->#{self.zoom_x},#{self.zoom_y}")
        end
      elsif @paldea_qa_titan_zoom
        self.zoom_x,self.zoom_y=@paldea_qa_titan_zoom
        @paldea_qa_titan_zoom=nil
      end
      result
    end
  end
end
Sprite_Character.prepend(PaldeaQATitanFieldScale::Render) if BlueKalosAndroidBoot.owned?
