# Three scoped Kalos repairs, for exact Android map revisions only.
module BluePocoKalosRepair
  ROOT = "Data/blue-poco-kalos-repair/"
  MAPS = {
    5074=>"580128009f026d386cad3a32555ad58b6cc4dc73463fa97abd7d3440874354a7",
    5076=>"deece06ab567f88ddf61c865e0218b092816cb79020f67696821aba089755593",
    5112=>"46a67899c217bd8d20af1f4d9b676c6f497b3e3d732da94ab4adac5fb8019281",
    5113=>"802ba86f5016aab6c55dc2cc7e7fbf5a46ec59cc387e590b7bb5134c59804f5c",
    5115=>"f5f2d9bc3c64e9ce24951e390759876337962d4cc79411a57000c64f069e03bb",
    5123=>"c60fcb2ade4f0066cdc79949c746d80ac8e657c7e822a54b3dfd0a76831b3745"
  }.freeze
  TILESET = "b331d589e6671d8080f2bed75e8fbc56f0a2af8669c7eef58359eac0d4dcc569"
  BOARD = "Blue_R07_Poco_Grass_5112"
  GRASS = 456
  EAST = (14..16).flat_map { |y| (8..11).map { |x| [x,y].freeze } }.freeze
  ROOST = :KALOSTM19
  ITEM_ID = 9781
  SHORE = [[25,23,551],[26,23,549],[27,23,392],[28,23,392],[13,22,544]].freeze
  SOUTH = {
    5074 => [17,24,[15,16,18,19], [0,5076,12,1,2,0]],
    5076 => [12,17,[10,11,13,14], [0,5123,24,1,2,0]]
  }.freeze
  def self.same?(path,digest)
    File.file?(path) && !File.symlink?(path) && @crypto.sha256(File.binread(path)) == digest
  end
  def self.enabled?(id); @valid && @valid[id]; end
  def self.stack(map,x,y); [map.data[x,y,0],map.data[x,y,1],map.data[x,y,2]]; end
  def self.events_for(mid,map)
    if SOUTH.key?(mid)
      x,y,all,target = SOUTH.fetch(mid)
      e=map.events[1]
      return [] unless e && [e.x,e.y] == [x,y] && e.pages.size==1
      page=e.pages[0]; c=page.condition
      return [] unless page.trigger==1 && page.through && page.list.map(&:code)==[201,0] &&
        page.list.first.parameters==target &&
        [:switch1_valid,:switch2_valid,:variable_valid,:self_switch_valid].none?{|k| c.public_send(k)}
      return [] unless all.all?{|nx| (y-1..y).all?{|ny|stack(map,nx,ny)==[386,0,0]}}
      return all.each_with_index.map do |nx,index|
        ev=Marshal.load(Marshal.dump(e)); ev.id=9751+index; ev.x=nx; ev.name="Kalos south exit"
        ev
      end
    end
    return [] unless mid==5115
    ev=RPG::Event.new(10,22); ev.id=ITEM_ID;ev.name="Kalos Route 8 Roost"
    page=ev.pages.first
    page.graphic.character_name="Object ball";page.graphic.direction=2
    page.direction_fix=true;page.move_type=0;page.trigger=0;page.through=false
    page.list=[RPG::EventCommand.new(355,0,["BluePocoKalosRepair.roost"]),RPG::EventCommand.new(0,0,[])]
    cleared=RPG::Event::Page.new
    cleared.condition.self_switch_valid=true;cleared.condition.self_switch_ch="A"
    cleared.through=true
    ev.pages << cleared
    [ev]
  end
  def self.roost
    return false unless $game_map&.map_id==5115 && enabled?(5115)
    key=[5115,ITEM_ID,"A"]
    return false if $game_self_switches[key] || !pbReceiveItem(ROOST)
    $game_self_switches[key]=true
    $game_map.need_refresh=true
    true
  end
  def self.prepare_geometry(mid,map)
    if mid==5112
      return false unless map.tileset_id==232 && [map.width,map.height]==[37,36] &&
          EAST.all?{|x,y| v=stack(map,x,y); v[1..2]==[0,0] && ((389..393).cover?(v[0]) || v[0]==GRASS)}
      EAST.each{|x,y|map.data[x,y,0]=GRASS}
    elsif mid==5115
      return false unless map.tileset_id==234 && [map.width,map.height]==[60,82]
      island=(21..25).flat_map{|y|(6..12).filter_map{|x|[x,y,392] if stack(map,x,y)[0]==392}}
      edits=SHORE+island
      return false unless stack(map,24,23)==[419,0,596] && stack(map,14,22)==[415,0,596] &&
        edits.all?{|x,y,base| v=stack(map,x,y);v[0,2]==[base,0] && [0,595].include?(v[2])}
      edits.each{|x,y,_|map.data[x,y,2]=0}
    elsif SOUTH.key?(mid)
      return false unless map.tileset_id==215
    else
      return false
    end
    true
  end
  def self.apply(engine,id)
    return false unless enabled?(id)
    raw=engine.instance_variable_get(:@map)
    return false unless raw && prepare_geometry(id,raw)
    events_for(id,raw).each do |event|
      # Replace only the prior patch's same-coordinate event or append a new one.
      prior=raw.events[event.id]
      next if prior && ([prior.x,prior.y]!=[event.x,event.y] ||
        ![event.name,"QA_LAVERRE_SOUTH_APRON_#{event.id-9750}"].include?(prior.name))
      next if raw.events.values.any?{|v|v.id!=event.id && [v.x,v.y]==[event.x,event.y]}
      raw.events[event.id]=event
      engine.events[event.id]=Game_Event.new(id,event,engine)
    end
    if id==5112
      engine.instance_variable_set(:@tileset_name,BOARD)
      {:@terrain_tags=>2,:@passages=>64,:@priorities=>0}.each do |name,value|
        table=Marshal.load(Marshal.dump(engine.instance_variable_get(name)))
        table.resize(464) if table.xsize<464
        table[GRASS]=value
        engine.instance_variable_set(name,table)
      end
    end
    true
  end
  module NativeMap
    def setup(mid,*args)
      result=super
      @blue_poco_kalos_rep_20261214=BluePocoKalosRepair.apply(self,mid)
      result
    end
    def updateTileset(*args)
      result=super
      @blue_poco_kalos_rep_20261214=BluePocoKalosRepair.apply(self,@map_id) if @map_id==5112 && @events
      result
    end
    def update(*args)
      unless instance_variable_defined?(:@blue_poco_kalos_rep_20261214)
        @blue_poco_kalos_rep_20261214=BluePocoKalosRepair.apply(self,@map_id)
      end
      super
    end
  end
  def self.bind!(crypto,atlas_sha)
    return if @valid
    @crypto=crypto
    return false unless same?("Data/Tilesets.rxdata",TILESET)
    @valid=MAPS.transform_keys{|id|id}.transform_values{|_|false}
    MAPS.each{|id,digest| @valid[id]=same?("Data/Map#{id}.rxdata",digest)}
    @valid[5112] &&= same?("Graphics/Tilesets/#{BOARD}.png",atlas_sha)
    @valid[5074] &&= @valid[5076] && @valid[5123]
    @valid[5076] &&= @valid[5074]
    @valid[5115] &&= same?("Graphics/Characters/Object ball.png", "749ce201df023237c76a5a1621ff21aa474ae04f6f6cb50aa051e43afe10fc7d")
    if @valid[5115]
      seed=GameData::Item.try_get(:KALOSTM94)
      @valid[5115] &&= !!(seed && GameData::Move.exists?(:ROOST))
      if @valid[5115] && !GameData::Item.exists?(ROOST)
        GameData::Item.register(id:ROOST,name:"TM19 (Kalos)",name_plural:"TM19 (Kalos)",
          pocket:seed.pocket,price:0,sell_price:0,field_use:3,battle_use:0,
          move: :ROOST,consumable:false,description:"Ensina Roost.")
      end
      @valid[5115] &&= GameData::Item.try_get(ROOST)&.move==:ROOST
    end
    Game_Map.prepend(NativeMap)
    BlueKalosAndroidPort.log("KALOS_NATIVE_REPAIR #{@valid.inspect}")
    true
  end
end
