# frozen_string_literal: true
# Paldea QA: through road signs must remain walkable, but use front-facing interaction.
module PaldeaWestRoadSignActionQA
  def over_trigger?
    return super unless defined?(PaldeaWestRoadDraftProfile) && PaldeaWestRoadDraftProfile.active? &&
      BlueKalosAndroidBoot.owned? && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
    spec={
      8020=>[43,34,8019,63,13,4,"Voltar ao Oeste 2",:from_west2],
      8007=>[49,15,8019,50,45,8,"Trilha para Medali",:porto_road]
    }[@map_id]
    return super unless spec && @event.is_a?(RPG::Event) && @trigger==0 && @through
    x,y,dest,dx,dy,dir,title,key=spec
    return super unless [@event.x,@event.y]==[x,y] && [@x,@y]==[x,y] &&
      @event.name=="Paldea: #{title} [QA]" && @event.pages.size==1
    page=@event.pages[0]
    return super unless page.through && page.trigger==0 && page.graphic.character_name=="PaldeaWestRoadSignQA"
    list=page.list
    return super unless list.map(&:code)==[111,201,412,0] &&
      list[0].parameters==[12,"PaldeaWestRoadDraft.allow?(:#{key},@event_id,get_character(0))"] &&
      list[1].parameters==[0,dest,dx,dy,dir,0]
    false
  end
end
if BlueKalosAndroidBoot.owned? && !Game_Event.ancestors.include?(PaldeaWestRoadSignActionQA)
  Game_Event.prepend(PaldeaWestRoadSignActionQA)
end

