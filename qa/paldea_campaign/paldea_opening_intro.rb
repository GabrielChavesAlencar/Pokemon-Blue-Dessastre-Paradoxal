# Ordered opening events; no mock intro credit, no save when a trigger is wrong.
module PaldeaOpeningIntro
  A=PaldeaOpeningStarter
  SPECS={
    :mom=>[8027,"Paldea: Mom at home [QA]",nil,"mom_met"],
    :gear=>[8027,"Paldea: bag and hat by the bed [QA]","mom_met","gear_ready"],
    :clavell=>[8000,A::EVENT_NAMES.fetch(:intro),"gear_ready","intro"],
  }.freeze
  LINES={
    :mom=>"Mãe: O diretor veio dar as boas-vindas. Pegue sua mochila e seu chapéu antes de sair.",
    :gear=>"Você se prepara para o primeiro dia na Academia.",
    :clavell=>"Clavell: Estes são Sprigatito, Fuecoco e Quaxly. Vamos à casa da Nemona para você escolher com calma."
  }.freeze

  def self.valid?(map,id,event,phase)
    expected=SPECS[phase]
    expected && map && event && id.is_a?(Integer) && id>0 &&
      map.map_id==expected[0] && map.events[id].equal?(event) &&
      event.respond_to?(:name) && event.name==expected[1]
  end

  def self.advance(global:,map:,id:,event:,phase:,display:)
    return :wrong_owner unless valid?(map,id,event,phase)
    _,_,previous,key=SPECS.fetch(phase)
    rows=A.current_state(global)
    return :already_done if rows[key]==true
    return :earlier_scene_required if previous && rows[previous]!=true
    display.call(LINES.fetch(phase))
    return :owner_changed unless valid?(map,id,event,phase) && A.current_state(global)==rows
    if phase==:clavell
      return A.record_intro(global:global,map:map,event_id:id,event:event)
    end
    global.instance_variable_set(A::STORE,rows.merge(key=>true).freeze)
    :done
  end
end
