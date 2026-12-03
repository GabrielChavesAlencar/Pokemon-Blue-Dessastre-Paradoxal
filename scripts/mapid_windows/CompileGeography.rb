# Windows MapID Lab runtime preparation. Loaded only during build-time compilation.
# Keep playthrough probes, test parties and synthetic saves out of this file.
module BlueMapIDCompileGeography
  def self.need(ok,message)
    raise message unless ok
  end

  def self.compile_johto(src)
    ids=(1000..1073).to_a
    data="Data/map_connections.dat"
    before=load_data(data)
    sides={"North"=>"N","South"=>"S","East"=>"E","West"=>"W"}
    expected=File.readlines(src,chomp:true).map do |line|
      a,sa,x,b,sb,y=line.split(",",-1)
      [Integer(a),sides.fetch(sa),Integer(x),Integer(b),sides.fetch(sb),Integer(y)]
    end
    need(expected.size==42 && expected.uniq==expected &&
         expected.all? { |r| ids.include?(r[0]) && ids.include?(r[3]) } &&
         expected.include?([1001,"N",0,1000,"S",0]),"audited Johto graph mismatch")
    need(before.is_a?(Array) && (before.flat_map { |r| r.values_at(0,3) } & ids).empty?,
         "native Kanto/base graph overlaps Johto")
    Compiler.send(:compile_connections,src)
    actual=load_data(data)
    need(actual==expected,"compiled native Johto graph mismatch")
    save_data(before+actual,data)
    need(load_data(data)==before+expected,"combined native graph mismatch")
    MapFactoryHelper.clear
    expected.size
  end
end
