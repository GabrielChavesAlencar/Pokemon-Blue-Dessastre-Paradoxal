# Optional Paldea Town Map overlay. Bind only to an explicitly authorized
# native raid-world coordinator after QA. Read-only; never touches a save,
# registry commit, metadata, fly destinations or Habitat Dex.
module MapIDPaldeaRaidTownMap
  PALDEA=41
  MAP_KEY="mapid_tera_raids".freeze
  LEGEND_KEY="mapid_tera_legend".freeze
  PALETTE={
    NORMAL:[175,174,155],FIGHTING:[214,90,76],FLYING:[150,173,239],POISON:[178,107,204],
    GROUND:[211,168,88],ROCK:[178,160,77],BUG:[151,182,50],GHOST:[110,118,192],
    STEEL:[165,187,196],FIRE:[243,105,60],WATER:[68,152,239],GRASS:[85,190,105],
    ELECTRIC:[244,209,54],PSYCHIC:[243,107,156],ICE:[106,213,223],DRAGON:[109,115,231],
    DARK:[108,99,110],FAIRY:[235,156,209]
  }.freeze
  PT={NORMAL:"Normal",FIGHTING:"Lutador",FLYING:"Voador",POISON:"Veneno",GROUND:"Terra",
      ROCK:"Pedra",BUG:"Inseto",GHOST:"Fantasma",STEEL:"Aço",FIRE:"Fogo",WATER:"Água",
      GRASS:"Planta",ELECTRIC:"Elétrico",PSYCHIC:"Psíquico",ICE:"Gelo",DRAGON:"Dragão",
      DARK:"Sombrio",FAIRY:"Fada"}.freeze
  def self.tr(pt,en)
    defined?(BlueLocale) && BlueLocale.enabled? ? pt : en
  end
  def self.type(raw)
    return nil unless raw.is_a?(Integer) && defined?(BluePaldeaTeraRaid::Catalog::TERA_TYPES)
    types=BluePaldeaTeraRaid::Catalog::TERA_TYPES
    return nil unless raw.between?(0,types.length-1)
    sym=types[raw].to_sym
    return nil unless GameData::Type.exists?(sym)
    sym
  end
  def self.type_name(sym)
    return tr("Tipo não confirmado","Unverified type") unless sym
    data=GameData::Type.try_get(sym)
    tr(PT.fetch(sym,data && data.name || sym.to_s),data && data.name || sym.to_s)
  end
  def self.area_name(id)
    if defined?(MapIDHabitatRuntime)
      return MapIDHabitatRuntime.map_name(id)
    end
    d=GameData::MapMetadata.try_get(id)
    d ? d.name.to_s : tr("Mapa #{id}","Map #{id}")
  end
  # Never retain raw den row, coordinates of crystals, boss/profile identity,
  # level, encounter ID, seed or stars. Coordinator owns the Orb gate,
  # day rotation and clear state. Read only the three public display fields.
  def self.project(rows)
    areas={}
    Array(rows).each do |den|
      next unless den.is_a?(Hash) && den["cleared"]!=true
      id=den["map_id"]
      next unless id.is_a?(Integer) && MapIDHabitatMaps.region_for(id)==PALDEA
      t=type(den["tera_type_id"])
      area=(areas[id]||={map:id,point:nil,total:0,black:0,types:{},black_types:{}})
      area[:total]+=1;area[:types][t]=(area[:types][t]||0)+1
      if den["black"]==true
        area[:black]+=1
        area[:black_types][t]=(area[:black_types][t]||0)+1
      end
    end
    clusters={};unmapped=[]
    areas.keys.sort.each do |id|
      a=areas[id]
      point=MapIDHabitatMaps.position(id)
      if point.is_a?(Array) && point.length==3 && point[0]==PALDEA &&
        point[1].is_a?(Integer) && point[2].is_a?(Integer) && point[1]>=0 && point[2]>=0
        a[:point]=point.dup.freeze
        key=point[1,2]
        group=(clusters[key]||={point:key,areas:[],total:0,black:0,types:{},black_types:{}})
        group[:areas]<<a;group[:total]+=a[:total];group[:black]+=a[:black]
        [:types,:black_types].each do |k|
          a[k].each{|t,n|group[k][t]=(group[k][t]||0)+n}
        end
      else
        unmapped<<a
      end
    end
    {clusters:clusters.values.sort_by{|c|c[:point]},unmapped:unmapped,
      total:areas.values.sum{|a|a[:total]},black:areas.values.sum{|a|a[:black]}}
  end
  def self.visible_projection
    return project([]) unless @coordinator
    # visible(nil) reads an authorized daily preview: no commit, no reward,
    # no gate bypass. Cleared dens are filtered by the native registry.
    project(@coordinator.visible(nil))
  rescue StandardError,ScriptError=>e
    warn("PALDEA_RAID_MAP_PROJECTION_REFUSED #{e.class}: #{e.message}")
    project([])
  end
  def self.tokens(types)
    types.sort_by{|t,_|t.to_s}.map{|t,n|"#{type_name(t)}#{n>1 ? " ×#{n}" : ""}"}
  end
  def self.bind!(coordinator,authorized:false)
    return false unless authorized.equal?(true) && defined?(MapIDPaldeaRaidWorld::Coordinator) &&
      coordinator.is_a?(MapIDPaldeaRaidWorld::Coordinator) &&
      coordinator.respond_to?(:visible) && defined?(PokemonRegionMap_Scene) &&
      defined?(MapIDHabitatMaps) && MapIDHabitatMaps.ready?
    @coordinator=coordinator
    PokemonRegionMap_Scene.prepend(Scene) unless PokemonRegionMap_Scene.ancestors.include?(Scene)
    true
  end
  def self.unbind
    @coordinator=nil
  end
  def self.bound?;!!@coordinator;end
  module Scene
    def mapid_raid_map_active?
      MapIDPaldeaRaidTownMap.bound? && @region==PALDEA && !@flyMap && @mode==0 &&
        @spritesMap && @spritesMap["map"] && !@spritesMap["map"].disposed? && @viewportMap && !@viewportMap.disposed?
    end
    def mapid_raid_map_remove
      if @spritesMap && @spritesMap[MAP_KEY]
        s=@spritesMap.delete(MAP_KEY);s.dispose unless s.disposed?
      end
      if @sprites && @sprites[LEGEND_KEY]
        s=@sprites.delete(LEGEND_KEY);s.dispose unless s.disposed?
      end
      @mapid_raid_projection=nil;@mapid_raid_signature=nil
      @mapid_raid_legend_signature=nil
    end
    def addBackgroundAndRegionSprite
      result=super
      @mapid_raid_next_poll=0
      mapid_raid_map_sync(true)
      result
    end
    def pbUpdate(*args,&block)
      result=super
      mapid_raid_map_sync(false)
      result
    end
    def mapid_raid_map_sync(force=false)
      unless mapid_raid_map_active?
        mapid_raid_map_remove if @mapid_raid_projection || (@spritesMap && @spritesMap[MAP_KEY])
        return
      end
      now=System.uptime
      if force || !@mapid_raid_next_poll || now>=@mapid_raid_next_poll
        @mapid_raid_next_poll=now+1.0
        @mapid_raid_projection=MapIDPaldeaRaidTownMap.visible_projection
        if @mapid_raid_projection[:total]==0
          mapid_raid_map_remove
          return
        end
        mapid_raid_draw_points if force || @mapid_raid_signature!=@mapid_raid_projection ||
          !@spritesMap[MAP_KEY] || @spritesMap[MAP_KEY].disposed?
      end
      return unless @mapid_raid_projection && @mapid_raid_projection[:total]>0
      map=@spritesMap["map"];overlay=@spritesMap[MAP_KEY]
      if overlay
        overlay.x=map.x;overlay.y=map.y
        overlay.zoom_x=map.zoom_x;overlay.zoom_y=map.zoom_y
        overlay.visible=map.visible
      end
      mapid_raid_draw_legend
    rescue StandardError,ScriptError=>e
      # A presentation fault must not affect the native map/Fly and should
      # not trigger repeated work every frame.
      warn("PALDEA_RAID_MAP_OVERLAY_REFUSED #{e.class}: #{e.message}")
      mapid_raid_map_remove
      @mapid_raid_next_poll=System.uptime+5
      nil
    end
    def mapid_raid_diamond(bitmap,cx,cy,r,color)
      (-r..r).each do |dy|
        span=r-dy.abs
        bitmap.fill_rect(cx-span,cy+dy,span*2+1,1,color)
      end
    end
    def mapid_raid_draw_points
      map=@spritesMap["map"]
      return unless map && map.bitmap
      overlay=@spritesMap[MAP_KEY]
      if overlay && (!overlay.bitmap || overlay.bitmap.width!=map.bitmap.width || overlay.bitmap.height!=map.bitmap.height)
        @spritesMap.delete(MAP_KEY);overlay.dispose;overlay=nil
      end
      unless overlay
        overlay=BitmapSprite.new(map.bitmap.width,map.bitmap.height,@viewportMap)
        overlay.z=24
        @spritesMap[MAP_KEY]=overlay
      end
      b=overlay.bitmap;b.clear;pbSetSmallFont(b)
      @mapid_raid_projection[:clusters].each do |group|
        # Map-level area anchor, no precise crystal tile coordinate.
        px,py=group[:point]
        cx=((px+0.5)*ARMSettings::SquareWidth).round
        cy=((py+0.5)*ARMSettings::SquareHeight).round
        next unless cx.between?(0,b.width-1) && cy.between?(0,b.height-1)
        type=group[:types].keys.length==1 ? group[:types].keys.first : nil
        rgb=PALETTE[type] || [93,203,246]
        # Black outline/secondary black diamond indicates at least one
        # active black crystal; do not disclose star count or boss identity.
        boundary=group[:black]>0 ? Color.new(15,16,31) : Color.new(249,248,255)
        mapid_raid_diamond(b,cx,cy,10,Color.new(7,17,32))
        mapid_raid_diamond(b,cx,cy,9,boundary)
        mapid_raid_diamond(b,cx,cy,7,Color.new(*rgb))
        if group[:black]>0
          mapid_raid_diamond(b,cx+7,cy-7,5,Color.new(245,242,255))
          mapid_raid_diamond(b,cx+7,cy-7,4,Color.new(13,10,22))
        end
        b.font.size=12;b.font.color=Color.new(5,13,24)
        b.draw_text(cx-10,cy-8,20,16,group[:total].to_s,1)
      end
      @mapid_raid_signature=@mapid_raid_projection
      @mapid_raid_legend_signature=nil
    end
    def mapid_raid_cursor_group
      points=@mapid_raid_projection[:clusters]
      return nil unless @mapX.is_a?(Numeric) && @mapY.is_a?(Numeric)
      # One grid cell tolerance acknowledges coarse Paldea anchors; no
      # attempt to identify a specific crystal at the cursor's precise tile.
      g=points.min_by{|c|(c[:point][0]-@mapX).abs+(c[:point][1]-@mapY).abs}
      return g if g && (g[:point][0]-@mapX).abs+(g[:point][1]-@mapY).abs<=1
      nil
    end
    def mapid_raid_wrap(bitmap,parts,width)
      lines=[];line=""
      parts.each do |piece|
        s=line.empty? ? piece : line+" · "+piece
        if !line.empty? && bitmap.text_size(s).width>width
          lines<<line;line=piece
        else
          line=s
        end
      end
      lines<<line unless line.empty?
      lines
    end
    def mapid_raid_draw_legend
      p=@mapid_raid_projection;group=mapid_raid_cursor_group
      sig=[p,group && group[:point]]
      return if sig==@mapid_raid_legend_signature && @sprites[LEGEND_KEY] && !@sprites[LEGEND_KEY].disposed?
      @mapid_raid_legend_signature=sig
      sprite=@sprites[LEGEND_KEY]
      unless sprite
        sprite=BitmapSprite.new(Graphics.width,226,@viewport)
        sprite.z=39;sprite.y=46
        @sprites[LEGEND_KEY]=sprite
      end
      b=sprite.bitmap;b.clear;pbSetSmallFont(b);b.font.size=15
      width=[Graphics.width-16,360].min
      pieces=[]
      if group
        names=group[:areas].map{|a|"#{MapIDPaldeaRaidTownMap.area_name(a[:map])} (#{a[:total]})"}
        pieces+=mapid_raid_wrap(b,names,width-12)
        pieces+=mapid_raid_wrap(b,MapIDPaldeaRaidTownMap.tokens(group[:types]),width-12)
        if group[:black]>0
          black=[MapIDPaldeaRaidTownMap.tr("Cristal preto","Black crystal")+" ×#{group[:black]}"]+
            MapIDPaldeaRaidTownMap.tokens(group[:black_types])
          pieces+=mapid_raid_wrap(b,black,width-12)
        end
      else
        pieces<<MapIDPaldeaRaidTownMap.tr("Mova o cursor até uma área marcada.","Move the cursor to a marked area.")
        if p[:unmapped].any?
          count=p[:unmapped].sum{|a|a[:total]}
          pieces<<MapIDPaldeaRaidTownMap.tr("#{count} sem ponto validado","#{count} without a verified marker")
          types={}
          p[:unmapped].each{|a|a[:types].each{|t,n|types[t]=(types[t]||0)+n}}
          pieces+=mapid_raid_wrap(b,MapIDPaldeaRaidTownMap.tokens(types),width-12)
        end
      end
      pieces=pieces.first(12)
      height=34+pieces.length*16
      x=(Graphics.width-width)/2
      b.fill_rect(x,0,width,height,Color.new(12,23,45,226))
      b.fill_rect(x,0,width,2,Color.new(125,209,255))
      title=MapIDPaldeaRaidTownMap.tr("Teraincursões: #{group ? group[:total] : p[:total]}",
        "Tera Raids: #{group ? group[:total] : p[:total]}")
      title+="  · "+MapIDPaldeaRaidTownMap.tr("Pretos #{p[:black]}","Black #{p[:black]}") if p[:black]>0 && !group
      b.font.color=Color.new(243,250,255);b.font.size=16
      b.draw_text(x+5,2,width-10,18,title,1)
      b.font.color=Color.new(255,211,121);b.font.size=13
      b.draw_text(x+5,20,width-10,15,MapIDPaldeaRaidTownMap.tr("Marcadores aproximados por área (2D)","Approximate area markers (2D)"),1)
      b.font.color=Color.new(237,246,255);b.font.size=15
      pieces.each_with_index{|line,i|b.draw_text(x+6,34+i*16,width-12,16,line,0)}
    end
    def pbEndScene(*args,&block)
      mapid_raid_map_remove
      super
    end
  end
end
