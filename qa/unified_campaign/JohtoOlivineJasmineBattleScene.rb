# Only native Battle::Scene inputs and observations. No engine outcome is replaced.
module JohtoOlivineJasmineBattleCheck
  MAGS=[:THUNDERBOLT,:SUPERSONIC,:SONICBOOM,:THUNDERWAVE].freeze
  TEAM=[[:MAGNEMITE,30,nil,MAGS,:MAGNETPULL],
        [:MAGNEMITE,30,nil,MAGS,:STURDY],
        [:STEELIX,35,:SITRUSBERRY,[:SCREECH,:SANDSTORM,:ROCKTHROW,:IRONTAIL],:STURDY]].freeze
  ITEMS=[:HYPERPOTION,:HYPERPOTION].freeze
  def self.check_map(id,inside,factory)
    m=$game_map
    label=inside ? "Olivine Gym Central Aisle Clean-Room QA" : "Olivine North Regional QA"
    shape=inside ? [13,29] : [72,70]
    need([m.map_id,m.name,[m.width,m.height],m.events.keys,m.metadata.outdoor_map]==[id,label,shape,inside ? [1,2] : [1],!inside] &&
         (!inside || (m.tileset_id==26 && m.data[6,23,2]==0)) &&
         $map_factory.equal?(factory) && factory.maps.compact.map(&:map_id)==[id] &&
         !$game_temp.player_transferring && !pbMapInterpreter.running?,"Mapa não é o candidato do vestíbulo")
    O.on_foot!
  end

  def self.event(city,room)
    ev=$game_map.events.fetch(1)
    need($game_map.map_id==city && [ev.x,ev.y,ev.trigger]==[12,12,1] && ev.over_trigger? &&
         ev.list.map(&:code)==[111,201,0,412,0] && ev.list[0].parameters==[12,CALL] &&
         ev.list[1].parameters==[0,room,6,26,8,0],"Porta nativa ou guarda não corresponde")
    ev
  end

  def self.enter(scene,city,room)
    event(city,room)
    row=O.cross(scene,{"source"=>city,"event"=>1,"threshold"=>[12,12],
                       "destination"=>room,"arrival"=>[6,26]},dry:true)
    need($game_player.direction==8,"Direção da entrada mudou")
    row
  end

  def self.talk(actor)
    need(O.position==@stand && !actor.starting && !pbMapInterpreter.running?,"Ação sem aproximação")
    $game_player.turn_generic(8)
    need($map_factory.getFacingTile(8,$game_player)==[@stand[0],6,5] &&
      $game_player.check_event_trigger_there([0]) && actor.starting,"A não iniciou Jasmine")
    i=pbMapInterpreter; i.setup_starting_event
    need(i.running? && i.instance_variable_get(:@event_id)==2,"Interpretador em outro ator")
    @armed=true
    limit=System.uptime+(@fighting ? 65 : 5)
    while i.running?
      i.update
      need(System.uptime<limit && !$game_temp.player_transferring,"Ação ficou pendente")
      Graphics.update
    end
    need(O.position==@stand && !actor.starting,"Ação alterou posição")
  ensure
    @armed=false
  end

  module Picker
    def create_battle_scene
      scene=super
      q=JohtoOlivineJasmineBattleCheck
      q.note_scene
      q.need(q.armed? && scene.is_a?(Battle::Scene) && scene.respond_to?(:pbUpdateSubstituteSprite,true) &&
             scene.respond_to?(:pbForceEndSpeech,true),"Cena não nativa")
      scene.extend(Controls)
      scene
    end
  end

  module Controls
    def pbStartBattle(battle)
      super
      q=JohtoOlivineJasmineBattleCheck
      tr=Array(battle.opponent).first
      @qa_foes=battle.pbParty(1).compact
      @qa_inputs=0
      ally=battle.pbParty(0).compact
      q.need(tr && battle.singleBattle? && Array(battle.opponent).length==1 &&
        [tr.trainer_type,tr.name,tr.version]==[TYPE,NAME,0] && tr.items==ITEMS &&
        @qa_foes.map { |p| [p.species,p.level,p.item_id,p.moves.map(&:id),p.ability_id] }==TEAM &&
        @qa_foes.all? { |p| p.hp==p.totalhp } &&
        ally.map { |p| [p.species,p.level,p.ability_id,p.moves.map(&:id)] }==[[:HAXORUS,100,:MOLDBREAKER,[:EARTHQUAKE]]] &&
        battle.decision==0 && q.before_win?,
        "Equipe nativa não coincide")
    end
    def pbCommandMenu(*); 0; end
    def pbFightMenu(idx,*)
      q=JohtoOlivineJasmineBattleCheck
      q.phase("OLIVINE_JASMINE_NATIVE_INPUT")
      i=@battle.battlers.fetch(idx).moves.index { |m| m && m.id==:EARTHQUAKE }
      q.need(idx==0 && @qa_inputs<8 && i && (yield i),"Ataque recusado")
      @qa_inputs+=1
    end
    def pbDisplayPausedMessage(text,&animation)
      pbDisplayMessage(text,true,&animation)
    end
    def pbDisplayConfirmMessage(text,*)
      JohtoOlivineJasmineBattleCheck.need(text.include?("Will you switch your Pokémon?"),"Prompt extra")
      false
    end
    def pbEndBattle(result)
      q=JohtoOlivineJasmineBattleCheck
      q.phase("OLIVINE_JASMINE_NATIVE_OUTCOME")
      q.need(q.before_win?,"Mineral antecipada")
      q.outcomes << [result,@battle.decision,*@qa_foes.map(&:hp),@qa_inputs]
      super
    end
  end
end
