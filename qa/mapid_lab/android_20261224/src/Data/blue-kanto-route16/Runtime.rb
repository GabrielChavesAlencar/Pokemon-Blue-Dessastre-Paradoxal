# frozen_string_literal: true
module BlueKantoPocoRoute16
  ROOT="Data/blue-kanto-route16/".freeze
  NAMES={653=>"Rota 16",654=>"Portaria da Rota 16",655=>"Casa do Fly"}.freeze
  CORE=%w[Map372.rxdata MapInfos.rxdata Tilesets.rxdata map_connections.dat map_metadata.dat items.dat blue-kanto-install.json].freeze
  def self.name(id)
    @index && @index[id] && NAMES[id]
  end

  module Names
    def pbGetMapNameFromId(id); BlueKantoPocoRoute16.name(id) || super; end
    def pbGetBasicMapNameFromId(id); BlueKantoPocoRoute16.name(id) || super; end
    private :pbGetMapNameFromId, :pbGetBasicMapNameFromId
  end

  def self.seam(rows,city,route,w,e)
    return false unless rows.is_a?(Array) && city==[60,49] && route==[54,49]
    edge=[372,w,0,653,e,0]
    row=rows[372]
    return false unless row.is_a?(Array) && row.any? { |a| [a[0],a[3]].sort==[369,372] }
    hits=row.select { |a| (a[0]==372 && a[1]==w) || (a[3]==372 && a[4]==w) }
    return true if hits==[edge] && rows[653]==[edge]
    return false unless hits.empty? && (!rows[653] || rows[653].empty?)
    row << edge
    rows[653]=[edge]
    true
  end

  module Connection
    def getMapConnections
      rows=super
      BlueKantoPocoRoute16.seam(rows,getMapDims(372),getMapDims(653),getMapEdge(372,"W"),getMapEdge(653,"E"))
      rows
    end
  end

  def self.bind!(crypto, manifest_sha)
    return true if @index
    seal=ROOT+"assets.sha256"
    return false unless File.file?(seal) && !File.symlink?(seal) &&
                        crypto.sha256(File.binread(seal))==manifest_sha
    pairs=File.binread(seal).lines.map { |s| s.strip.split("  ",2) }
    expected=CORE.map { |f| "Data/"+f }+%w[Data/Map653.rxdata Data/Map654.rxdata Data/Map655.rxdata
      Graphics/Characters/BlueKantoR16_136_1.png Graphics/Characters/BlueKantoR16_136_3.png
      Graphics/Characters/BlueKantoR16_138_1.png]+%w[Fly.rb MapNames.rxdata].map { |f| ROOT+f }
    return false unless pairs.map(&:last).sort==expected.sort
    return false unless pairs.all? { |sha,p| sha.match?(/\A[0-9a-f]{64}\z/) &&
                        File.file?(p) && !File.symlink?(p) && crypto.sha256(File.binread(p))==sha }
    index=load_data(ROOT+"MapNames.rxdata")
    return false unless index.is_a?(Hash) && index.keys.sort==NAMES.keys.sort
    return false unless defined?(GameData::MapMetadata) && defined?(MapFactoryHelper) &&
                        defined?(BlueRegionalPolicy) && defined?(BlueKantoPilot) &&
                        NAMES.keys.none? { |id| GameData::MapMetadata.try_get(id) }
    raw=load_data("Data/map_connections.dat")
    return false unless raw.is_a?(Array) && raw.any? { |r| r==[372,"E",0,369,"W",0] } &&
                        raw.none? { |r| [r[0],r[3]].include?(653) ||
                          (r[0]==372 && r[1]=="W") || (r[3]==372 && r[4]=="W") }
    load ROOT+"Fly.rb"
    return false unless BlueKantoRoute16Fly.exact_hm?(GameData::Item,:HM01,:CUT) &&
                        BlueKantoRoute16Fly.exact_hm?(GameData::Item,:HM02,:FLY)
    NAMES.each do |id,label|
      GameData::MapMetadata.register(id:id,real_name:label,outdoor_map:id==653,announce_location:id==653)
    end
    @index=index
    Object.prepend(Names)
    MapFactoryHelper.singleton_class.prepend(Connection)
    true
  end
end
