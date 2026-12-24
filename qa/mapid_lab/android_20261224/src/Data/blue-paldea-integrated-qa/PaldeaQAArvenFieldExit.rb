# Arven's existing map sheet. This actor is only a visual in owned Titan scenes.
module PaldeaQAArvenField
  SHEET="trainer_PALDEA_QA_ARVEN".freeze
  PIN="0468d117c214defd4dd04a3937d445e6e1fa0b2aed0322136f2a45e22ac45403".freeze
  DELTA={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  MEALS={
    8014=>[6,"Paldea: Arven shares the Sweet Herba Mystica [QA]",:klawf],
    8018=>[6,"Paldea: Legends sky meal [QA]",:sky],
    8023=>[8,"Paldea: Legends steel meal [QA]",:steel],
    8034=>[5,"Paldea: Arven shares the Sour Herba Mystica [QA]",:asado],
    8036=>[6,"Paldea: Legends dragon meal [QA]",:dragon]
  }.freeze

  class Visual < Game_Character
    def initialize(map)
      super(map)
      self.character_name=SHEET
      self.move_speed=3
    end
    # This actor must not call route triggers or alter the player/map.
    def triggerLeaveTile; end
    def check_event_trigger_touch(*); end
    def pbCheckEventTriggerAfterTurning; end
  end

  def self.completed?(quest,global)
    return false unless global
    case quest
    when :klawf then PaldeaKlawfTrial.dash_unlocked?(global)
    when :asado then PaldeaAsadoTitan.glide_receipt?(global)
    else PaldeaLegendsTrail.titan_receipt?(global,quest)
    end
  end

  def self.clear
    if @sprite
      @spriteset.usersprites.delete(@sprite) if @spriteset && @spriteset.respond_to?(:usersprites)
      @sprite.dispose unless @sprite.disposed?
    end
    @sprite=@spriteset=@actor=@data=nil
  end

  def self.enter(quest)
    return unless $scene.is_a?(Scene_Map) && $game_map && $game_player && MEALS[$game_map.map_id] &&
      MEALS[$game_map.map_id][2]==quest && !completed?(quest,$PokemonGlobal)
    if !@data || @data[:id]!=$game_map.map_id || @data[:depart]
      clear
      @data={:id=>$game_map.map_id,:quest=>quest,:side=>nil,:depart=>nil,:steps=>0}
    end
    tick
  end

  def self.available?(actor,map,hero,d)
    delta=DELTA[d]
    x,y=hero.x+delta[0],hero.y+delta[1]
    return false unless map.valid?(x,y) && actor.passable?(hero.x,hero.y,d)
    !map.events.values.any? { |e| e.x==x && e.y==y && !e.transparent && !e.character_name.empty? }
  end

  def self.place
    h=$game_player
    lateral=[2,8].include?(h.direction) ? [6,4,2,8] : [2,8,6,4]
    order=[@data[:side],*lateral].compact.uniq
    side=order.find { |d| available?(@actor,$game_map,h,d) }
    unless side
      @actor.transparent=true
      return
    end
    dx,dy=DELTA.fetch(side)
    @actor.moveto(h.x+dx,h.y+dy) unless [@actor.x,@actor.y]==[h.x+dx,h.y+dy]
    @actor.transparent=false
    @actor.direction=10-side
    @data[:side]=side
  end

  def self.depart!
    return unless @data
    @data[:depart]=System.uptime
    @data[:steps]=0
    Paldea02.note("ARVEN_QA_FIELD departing #{@data[:id]} #{@data[:quest]}")
  end

  def self.tick
    return unless @data && $scene.is_a?(Scene_Map) && $game_map && $game_player && $game_temp
    return if $game_temp.in_battle || $game_temp.player_transferring
    return clear if @data[:id]!=$game_map.map_id
    ss=$scene.spriteset($game_map.map_id)
    return unless ss && ss.map.equal?($game_map)
    if !@sprite || @sprite.disposed? || !@spriteset.equal?(ss)
      @spriteset.usersprites.delete(@sprite) if @sprite && @spriteset && @spriteset.respond_to?(:usersprites)
      @sprite.dispose if @sprite && !@sprite.disposed?
      @actor=Visual.new($game_map)
      @spriteset=ss
      place
      @sprite=Sprite_Character.new(Spriteset_Map.viewport,@actor)
      ss.addUserSprite(@sprite)
      Paldea02.note("ARVEN_QA_FIELD shown #{@data[:id]} #{@data[:quest]} #{@actor.x},#{@actor.y}") unless @actor.transparent
    end
    if @data[:depart]
      elapsed=System.uptime-@data[:depart]
      if elapsed>=1.05
        Paldea02.note("ARVEN_QA_FIELD left #{@data[:id]} #{@data[:quest]} steps=#{@data[:steps]}")
        return clear
      end
      away=@data[:side]
      if away && @data[:steps]<2 && !@actor.moving? && @actor.passable?(@actor.x,@actor.y,away)
        @actor.move_generic(away)
        @data[:steps]+=1
      end
      @actor.opacity=(255*[1.0,(1.05-elapsed)/0.70].min).floor
      @actor.update
    elsif !$game_player.moving? && !@actor.moving?
      place
      @actor.update
    end
  rescue StandardError=>e
    Paldea02.fail_at("ARVEN_QA_FIELD_FAIL",e)
    clear
  end

  def self.events_visible?(event)
    info=MEALS[event.map_id]
    return true unless info && event.id==info[0] && event.name==info[1]
    return false if completed?(info[2],$PokemonGlobal)
    return true unless @data && @data[:id]==event.map_id && @actor && !@actor.transparent
    false
  end

  def self.after(quest)
    depart! if @data && @data[:quest]==quest && completed?(quest,$PokemonGlobal)
  end

  module Legends
    def action(quest,step,id,event)
      relevant=[:sky,:steel,:dragon].include?(quest) &&
        ([:rematch,:meal].include?(step) || (quest==:steel && step==:trace4)) &&
        owner?(quest,step,$game_map,event,id,$game_player) && active_step?($PokemonGlobal,quest,step)
      PaldeaQAArvenField.enter(quest) if relevant
      result=super
      PaldeaQAArvenField.after(quest) if relevant
      result
    end
  end
  module Asado
    def action(id,event,key,x,y)
      relevant=[:pursuit,:meal].include?(key) && at?(id,event,key,x,y) &&
        PaldeaTreasureHunt.briefed?($PokemonGlobal) && stage($PokemonGlobal)==PaldeaAsadoTitan::STEPS.fetch(key)
      PaldeaQAArvenField.enter(:asado) if relevant
      result=super
      PaldeaQAArvenField.after(:asado) if relevant
      result
    end
  end
  module KlawfOut
    def on_event(id,event,phase)
      relevant=phase==:chase && $game_map && $game_map.map_id==8014 && $game_player &&
        [$game_player.x,$game_player.y]==[41,17] &&
        PaldeaKlawfTrial::F.owner?($game_map,event,id,PaldeaKlawfTrial::LABELS[phase]) &&
        active?($PokemonGlobal,phase)
      PaldeaQAArvenField.enter(:klawf) if relevant
      super
    end
  end
  module KlawfMeal
    def meal(id,event,x,y)
      relevant=$game_map && $game_map.map_id==8014 && $game_player &&
        [$game_player.x,$game_player.y]==[x,y] && PaldeaKlawfTrial.stage($PokemonGlobal)==:herba_room &&
        PaldeaKlawfTrial::F.owner?($game_map,event,id,PaldeaKlawfTrial::LABELS[:meal])
      PaldeaQAArvenField.enter(:klawf) if relevant
      result=super
      PaldeaQAArvenField.after(:klawf) if relevant
      result
    end
  end
  module Render
    def update
      result=super
      if @character.is_a?(Game_Event) && !PaldeaQAArvenField.events_visible?(@character)
        self.visible=false
      end
      result
    end
  end

  def self.bind!
    return unless BlueKalosAndroidBoot.owned?
    PaldeaAndroidDisposableProfile.verify!("Graphics/Characters/"+SHEET+".png",PIN,BlueMapIDKalosStartSeal.crypto,2_000_000)
    PaldeaLegendsTrail.singleton_class.prepend(Legends)
    PaldeaAsadoTitan.singleton_class.prepend(Asado)
    PaldeaKlawfOutdoors.singleton_class.prepend(KlawfOut)
    PaldeaKlawfDen.singleton_class.prepend(KlawfMeal)
    Sprite_Character.prepend(Render)
    EventHandlers.add(:on_frame_update,:paldea_qa_arven_field,proc { PaldeaQAArvenField.tick })
    Paldea02.note("ARVEN_QA_FIELD_BOUND")
  rescue StandardError=>e
    Paldea02.fail_at("ARVEN_QA_FIELD_FAIL",e)
  end
end
PaldeaQAArvenField.bind!
