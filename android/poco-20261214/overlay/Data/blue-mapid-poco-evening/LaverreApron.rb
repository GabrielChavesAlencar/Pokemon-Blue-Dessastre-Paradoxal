# Extends the existing signed player-touch exit across its open five-tile apron.
module BluePocoLaverreApron
  TILES = "b331d589e6671d8080f2bed75e8fbc56f0a2af8669c7eef58359eac0d4dcc569"
  PLAN = {
    5074 => ["580128009f026d386cad3a32555ad58b6cc4dc73463fa97abd7d3440874354a7",17,24,[15,16,18,19], [0,5076,12,1,2,0]],
    5076 => ["deece06ab567f88ddf61c865e0218b092816cb79020f67696821aba089755593",12,17,[10,11,13,14], [0,5123,24,1,2,0]]
  }.freeze
  def self.same?(path,digest)
    File.file?(path) && !File.symlink?(path) && BlueMapIDKalosStartSeal.crypto.sha256(File.binread(path)) == digest
  end
  def self.add_to_map(mid,map,tileset)
    plan=PLAN[mid]
    return false unless plan && map && tileset
    digest,x,y,neighbors,destination=plan
    return false unless y == map.height-1 && same?("Data/Map%03d.rxdata" % mid,digest) &&
      same?("Data/Tilesets.rxdata", TILES)
    e=map.events[1]
    return false unless e && [e.x,e.y]==[x,y] && e.pages.size==1
    page=e.pages[0]; conditional=page.condition
    return false unless page.trigger==1 && page.through &&
      [:switch1_valid,:switch2_valid,:variable_valid,:self_switch_valid].all? { |k| !conditional.public_send(k) } &&
      page.list.map(&:code)==[201,0] && page.list.first.parameters==destination
    edits=neighbors.each_with_index.map do |nx,i|
      id=9751+i
      return false if map.events.key?(id) || map.events.values.any?{|event| [event.x,event.y]==[nx,y]} ||
        ![y,y-1].all?{|ny| (0..2).map{|z|map.data[nx,ny,z]}==[386,0,0]} ||
        tileset.passages[386] & 15 != 0
      dup=Marshal.load(Marshal.dump(e)); dup.id=id; dup.x=nx; dup.name="QA_LAVERRE_SOUTH_APRON_#{i+1}"
      [id,dup]
    end
    edits.each{|id,event|map.events[id]=event}
    true
  rescue StandardError
    false
  end
  def self.install!
    return false if @installed || !defined?(EventHandlers)
    EventHandlers.add(:on_game_map_setup,:blue_poco_laverre_south_apron,proc { |mid,map,tileset| add_to_map(mid,map,tileset) })
    @installed=true
  end
end

