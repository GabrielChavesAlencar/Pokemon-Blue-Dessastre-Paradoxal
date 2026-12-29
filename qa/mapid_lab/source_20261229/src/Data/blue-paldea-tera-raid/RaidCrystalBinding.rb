# Native Paldea Tera crystal map binding. INACTIVE until install! is explicitly authorized.
# Only native-read APIs from this game's Scene_Map/Spriteset_Map/Game_Event are used.
# No JSON/Digest/Date or load-time hooks, no map reset, no story or save writes.
module MapIDPaldeaRaidCrystals
  MARKER=:@blue_paldea_tera_crystal_v1
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.freeze
  class BindError < StandardError;end
  def self.need(ok,msg);raise BindError,msg unless ok;end
  def self.copy(v);Marshal.load(Marshal.dump(v));end

  # Actual native APIs audited in installed QA02 scripts:
  # Scene_Map#spriteset(map_id), Spriteset_Map#map and .viewport,
  # @character_sprites, Sprite_Character.new(viewport, character).
  # Verify Scene_Map fallback never returns another map's spriteset.
  class NativeVisual
    attr_reader :last_error
    def sprite_character(sprite)
      sprite.respond_to?(:character) ? sprite.character : sprite.instance_variable_get(:@character)
    end
    def resources(map)
      return nil unless $scene && $scene.respond_to?(:spriteset) &&
        defined?(Spriteset_Map) && Spriteset_Map.respond_to?(:viewport) && defined?(Sprite_Character)
      set=$scene.spriteset(map.map_id)
      return nil unless set && set.respond_to?(:map) && set.map.equal?(map)
      list=set.instance_variable_get(:@character_sprites)
      view=Spriteset_Map.viewport
      return nil unless list.is_a?(Array)&&!list.frozen?&&view
      [list,view]
    end
    def dispose(sprite)
      sprite.visible=false if sprite.respond_to?(:visible=)
      sprite.dispose unless sprite.respond_to?(:disposed?) && sprite.disposed?
    rescue StandardError=>e
      @last_error="Raid sprite disposal: #{e.message}"
    end
    # Prepare all replacement sprites first, leaving ordinary sprites alone.
    # Only after successful construction does the block mutate map.events.
    # Disposing removed owned sprites is last; no full spriteset recreation.
    def sync(map:,remove:,add:)
      @last_error=nil
      r=resources(map)
      return false unless r
      list,viewport=r
      before=list.dup
      gone=[]
      remove.each do |event|
        found=list.select{|sprite|sprite_character(sprite).equal?(event)}
        MapIDPaldeaRaidCrystals.need(found.length==1,"Exact old crystal sprite not found")
        gone.concat(found)
      end
      made=[]
      committed=false
      begin
        add.each do |event|
          sprite=Sprite_Character.new(viewport,event)
          made << sprite
          MapIDPaldeaRaidCrystals.need(sprite_character(sprite).equal?(event),"Wrong native crystal sprite")
        end
        MapIDPaldeaRaidCrystals.need(list.length==before.length && list.zip(before).all?{|a,b|a.equal?(b)},
          "Native sprite list changed during crystal refresh")
        yield
        list.replace(before.reject{|s|gone.any?{|g|g.equal?(s)}}+made)
        committed=true
        gone.each{|s|dispose(s)}
        true
      rescue StandardError=>e
        @last_error=e.message
        list.replace(before) unless committed
        made.each{|s|dispose(s)} unless committed
        false
      end
    rescue StandardError=>e
      @last_error=e.message
      false
    end
  end

  class Binder
    attr_reader :last_error
    def initialize(coordinator:,anchors:,interaction:,authorized_copy:false,visual:NativeVisual.new,
                   now:-> { Time.now },asset_available:->(name) { File.file?("Graphics/Characters/#{name}.png") },
                   safe_now:nil)
      @coordinator,@interaction,@visual,@now,@asset_available,@safe_now=
        coordinator,interaction,visual,now,asset_available,safe_now
      @authorized=authorized_copy.equal?(true)
      @anchors={}
      positions=[]
      MapIDPaldeaRaidCrystals.need(anchors.is_a?(Array),"Missing anchor manifest")
      anchors.each do |a|
        id,mid,x,y,fx,fy,facing=a.values_at("id","map_id","x","y","front_x","front_y","facing")
        d=DIR[facing]
        MapIDPaldeaRaidCrystals.need(a["engine_verified"]==true &&
          id.is_a?(String)&&id.match?(/\A[A-Za-z0-9_-]+\z/)&&!@anchors.key?(id)&&
          mid.is_a?(Integer)&&mid.between?(8000,8999)&&[x,y,fx,fy].all?{|v|v.is_a?(Integer)&&v>=0}&&
          d&&[fx+d[0],fy+d[1]]==[x,y]&&!positions.include?([mid,x,y]),
          "Unverified or invalid crystal anchor")
        positions << [mid,x,y]
        @anchors[id]=MapIDPaldeaRaidCrystals.copy(a).freeze
      end
      @anchors.freeze
      @interacting=false
      @force=true
      @last_poll=nil
      @last_stamp=nil
    end
    def authorized?
      @authorized && !@anchors.empty? && @interaction.respond_to?(:call) &&
        @visual.respond_to?(:sync) && @coordinator.respond_to?(:ready?) && @coordinator.ready?
    rescue StandardError
      false
    end
    def gate?
      authorized? && MapIDPaldeaRaidWorld::Gate.open?($PokemonGlobal,$bag)
    end
    def graphic(den)
      n=den["tera_type_id"]
      return nil unless n.is_a?(Integer)&&n.between?(0,17)
      type=BluePaldeaTeraRaid::Catalog::TERA_TYPES[n]
      return nil unless type.is_a?(String)&&defined?(GameData::Type)&&GameData::Type.exists?(type.to_sym)&&
        GameData::Type.get(type.to_sym).id==type.to_sym
      black=den["black"];star=den["star"]
      return nil unless [true,false].include?(black)&&star.is_a?(Integer)&&star.between?(1,6)&&black==(star==6)
      name=black ? "BluePaldeaRaidCrystalBlack" : "BluePaldeaRaidCrystal_#{type}"
      @asset_available.call(name)==true ? name : nil
    rescue StandardError
      nil
    end
    def marker(den,asset)
      ["blue_paldea_tera_crystal_v1",den.fetch("id"),den.fetch("map_id"),den.fetch("x"),den.fetch("y"),
        den.fetch("seed"),den.fetch("encounter_id"),den.fetch("tera_type_id"),den.fetch("black"),asset].freeze
    end
    # Only events actually authored by this binder carry the primitive marker.
    # A native event merely sharing a name/position must NEVER be deleted.
    def owned?(map,event)
      m=event.instance_variable_get(MARKER) if event
      m.is_a?(Array)&&m.length==10&&m[0]=="blue_paldea_tera_crystal_v1"&&m[2]==map.map_id&&
        m[1].is_a?(String)&&event.name==MapIDPaldeaRaidWorld.event_name(m[1])&&event.trigger==0
    rescue StandardError
      false
    end
    def owner_mark(event)
      event.instance_variable_get(MARKER)
    end
    def valid_anchor?(map,den)
      a=@anchors[den["id"]]
      a && a.values_at("map_id","x","y")==den.values_at("map_id","x","y")&&map.map_id==a["map_id"]&&
        map.valid?(a["x"],a["y"])&&map.valid?(a["front_x"],a["front_y"])
    end
    def build(map,eid,den,asset)
      raw=RPG::Event.new(den.fetch("x"),den.fetch("y"))
      raw.id=eid
      raw.name=MapIDPaldeaRaidWorld.event_name(den.fetch("id"))
      page=raw.pages.first
      MapIDPaldeaRaidCrystals.need(page,"Native crystal page missing")
      page.graphic.character_name=asset
      page.graphic.direction=2
      page.graphic.pattern=0
      page.move_type=0
      page.walk_anime=false
      page.step_anime=false
      page.direction_fix=true
      page.through=true
      page.trigger=0
      page.list=[RPG::EventCommand.new(355,0,["MapIDPaldeaRaidCrystals.dispatch(self, #{den.fetch('id').inspect})"]),
                 RPG::EventCommand.new(0,0,[])]
      actor=Game_Event.new(map.map_id,raw,map)
      actor.through=true
      actor.instance_variable_set(MARKER,marker(den,asset))
      MapIDPaldeaRaidCrystals.need(actor.name==raw.name&&[actor.x,actor.y]==[raw.x,raw.y]&&
        actor.trigger==0&&actor.through==true,"Native event failed crystal bind")
      actor
    end
    def reconcile(map,cold:false)
      @last_error=nil
      return false unless map && map.events.is_a?(Hash)
      source=map.events
      original=source.dup
      existing=original.select{|_,e|owned?(map,e)}
      # Gate FIRST, before registry, any actor allocation or asset handling.
      dens=gate? ? @coordinator.visible(map.map_id) : []
      wanted={}
      dens.each do |den|
        next unless valid_anchor?(map,den)
        sprite=graphic(den)
        next unless sprite
        pos=den.values_at("x","y")
        next if original.any?{|eid,e|!existing.key?(eid)&&[e.x,e.y]==pos}
        wanted[den.fetch("id")]=[den,sprite]
      end
      keep={}
      add=[]
      next_id=(original.keys.select{|i|i.is_a?(Integer)}.max||0)+1
      wanted.each do |id,(den,sprite)|
        target=marker(den,sprite)
        candidate=existing.find{|eid,e|!keep.key?(eid)&&owner_mark(e)==target&&[e.x,e.y]==den.values_at("x","y")&&e.through==true}
        if candidate
          keep[candidate[0]]=candidate[1]
        else
          add << [next_id,build(map,next_id,den,sprite)]
          next_id+=1
        end
      end
      gone=existing.reject{|eid,_|keep.key?(eid)}
      return true if gone.empty?&&add.empty?
      replacements=original.reject{|eid,_|gone.key?(eid)}
      add.each{|eid,e|MapIDPaldeaRaidCrystals.need(!replacements.key?(eid),"Event ID collision");replacements[eid]=e}
      changed=false
      begin
        if cold
          source.replace(replacements)
          changed=true
        else
          ok=@visual.sync(map:map,remove:gone.values,add:add.map(&:last)) do
            MapIDPaldeaRaidCrystals.need(map.events.equal?(source)&&source==original,"Map events changed while refreshing")
            source.replace(replacements)
            changed=true
          end
          MapIDPaldeaRaidCrystals.need(ok&&changed,@visual.respond_to?(:last_error) ? (@visual.last_error||"Native spriteset unavailable") : "Native spriteset unavailable")
        end
        # Native setter is not part of sprite/event commit; a failed setter
        # must never undo successful live sprite changes.
        begin
          map.need_refresh=true if map.respond_to?(:need_refresh=)
        rescue StandardError=>e
          @last_error=e.message
        end
        true
      rescue StandardError=>e
        source.replace(original) if changed
        @last_error=e.message
        false
      end
    rescue StandardError=>e
      @last_error=e.message
      false
    end
    def on_load(map)
      reconcile(map,cold:true)
      @force=true
    end
    def safe_to_refresh?(map)
      return false if @interacting||!map.equal?($game_map)
      return @safe_now.call(map)==true if @safe_now
      return false if !$game_temp || ($game_temp.respond_to?(:in_battle)&&$game_temp.in_battle) ||
        ($game_temp.respond_to?(:player_transferring)&&$game_temp.player_transferring) ||
        ($game_temp.respond_to?(:in_menu)&&$game_temp.in_menu)
      interpreter=(map.interpreter if map.respond_to?(:interpreter)) ||
        ($game_system.map_interpreter if $game_system && $game_system.respond_to?(:map_interpreter))
      interpreter && interpreter.respond_to?(:running?) && !interpreter.running?
    rescue StandardError
      false
    end
    def tick(map)
      return false unless map.equal?($game_map)&&!@interacting
      current=@now.call
      poll=[map.object_id,current.to_i]
      return false if @last_poll==poll
      @last_poll=poll
      return false unless safe_to_refresh?(map)
      # O(1) throttle; full 69-den registry is NOT recomputed each render frame.
      # A claim/clear changes the registry object; midnight or Orb grant changes
      # the stamp; a Continue/setup explicitly forces refresh.
      w=$PokemonGlobal
      stamp=[map.object_id,w&&w.object_id,current.strftime("%Y-%m-%d"),gate?,
        w&&w.instance_variable_get(MapIDPaldeaRaidWorld::STORE)&.object_id]
      return true if !@force && @last_stamp==stamp
      ok=reconcile(map,cold:false)
      if ok
        @last_stamp=stamp
        @force=false
      end
      ok
    end
    def dispatch(interpreter,id)
      return :locked unless gate?&&!@interacting&&interpreter&&interpreter.respond_to?(:get_self)
      map=$game_map
      return :locked unless map&&map.events.is_a?(Hash)
      actor=interpreter.get_self
      pair=map.events.find{|_,event|event.equal?(actor)}
      return :locked unless pair&&owned?(map,actor)&&owner_mark(actor)[1]==id
      snapshot=@coordinator.owned_snapshot(id,pair[0],actor)
      return :locked unless snapshot
      den=snapshot[1];sprite=graphic(den)
      unless sprite&&owner_mark(actor)==marker(den,sprite)
        @force=true
        return :locked
      end
      @interacting=true
      begin
        @interaction.call(@coordinator,id,pair[0],actor)
      ensure
        @interacting=false
        # Do NOT delete the executing Game_Event while its interpreter is
        # running. Next safe native update removes a cleared den's sprite.
        @force=true
      end
    end
    # Through=true ensures the crystal does not create a collision. Some
    # Essentials donors exclude through events from check_event_trigger_there;
    # only if the native check did not start ANY event, honor action button 0
    # for the exact approved adjacent crystal. No step/touch trigger.
    def try_action(hero,triggers)
      return false unless gate?&&!@interacting&&hero.equal?($game_player)&&
        triggers.respond_to?(:include?)&&triggers.include?(0)&&$game_map
      d=DIR[hero.direction]
      return false unless d
      pos=[hero.x+d[0],hero.y+d[1]]
      pair=$game_map.events.find{|_,e|owned?($game_map,e)&&[e.x,e.y]==pos}
      return false unless pair
      eid,actor=pair
      id=owner_mark(actor)[1]
      snapshot=@coordinator.owned_snapshot(id,eid,actor)
      return false unless snapshot&&actor.respond_to?(:start)
      den=snapshot[1];sprite=graphic(den)
      unless sprite&&owner_mark(actor)==marker(den,sprite)
        @force=true
        return false
      end
      actor.start
      true
    end
  end

  module MapHooks
    def setup(*args,&block)
      result=super
      MapIDPaldeaRaidCrystals.binder&.on_load(self)
      result
    end
    def update(*args,&block)
      result=super
      MapIDPaldeaRaidCrystals.binder&.tick(self)
      result
    end
  end
  module SpriteHooks
    def initialize(map=nil,*args,&block)
      # Cached Continue/live map objects may already be loaded; patch before
      # native initialization creates its own sprites, not by resetting scene.
      MapIDPaldeaRaidCrystals.binder&.on_load(map||$game_map)
      super
    end
  end
  module ActionHooks
    def check_event_trigger_there(*args,&block)
      result=super
      return result if result
      MapIDPaldeaRaidCrystals.binder&.try_action(self,args[0]) ? true : result
    end
  end
  def self.binder;@binder;end
  def self.dispatch(interpreter,id)
    @binder ? @binder.dispatch(interpreter,id) : :locked
  end
  # Explicit call only, after authorized anchors/combat/integration QA. Merely
  # loading this source does not prepend a hook or touch a live event.
  def self.install!(candidate)
    return false unless candidate.is_a?(Binder)&&candidate.authorized?&&
      defined?(Game_Map)&&defined?(Spriteset_Map)&&defined?(Game_Player)&&
      Game_Map.method_defined?(:setup)&&Game_Map.method_defined?(:update)&&
      (Game_Player.method_defined?(:check_event_trigger_there)||
       Game_Player.private_method_defined?(:check_event_trigger_there))&&
      Spriteset_Map.respond_to?(:viewport)
    return false if @binder&&!@binder.equal?(candidate)
    Game_Map.prepend(MapHooks) unless Game_Map.ancestors.include?(MapHooks)
    Spriteset_Map.prepend(SpriteHooks) unless Spriteset_Map.ancestors.include?(SpriteHooks)
    Game_Player.prepend(ActionHooks) unless Game_Player.ancestors.include?(ActionHooks)
    @binder=candidate
    true
  end
end
