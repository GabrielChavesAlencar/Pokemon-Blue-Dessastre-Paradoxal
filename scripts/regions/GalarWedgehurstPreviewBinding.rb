require "json"
# Inert loader for a fully sealed Windows Wedgehurst candidate. The generated
# installer manifest must pin every supplied hash. It does not save or warp.
module BlueGalarWedgehurstPreviewBinding
  ROLES=[:center,:lab,:magnolia,:r01,:r02,:town].freeze
  CENTER_QA=7098
  def self.attach!(payload:,pin:,verify_blob:,verify_map:,verify_dex:,owner_weald:,start_encounters:,outer_ready: -> { true })
    return false if @attached || @attempted || !defined?(BlueGalarWedgehurstChapter) ||
      !defined?(Scene_Map) || !defined?(PokemonMapFactory) || !defined?(EventHandlers) ||
      !Scene_Map.method_defined?(:transfer_player) || !PokemonMapFactory.method_defined?(:setCurrentMap) ||
      ![verify_blob,verify_map,verify_dex,owner_weald,start_encounters,outer_ready].all?{|f|f.is_a?(Proc)} ||
      !hex?(pin) || !payload.is_a?(String) || verify_blob.call(payload,pin)!=true
    data=JSON.parse(payload)
    return false unless data.is_a?(Hash)&&data["qa_center"]==CENTER_QA&&data["native"]==false&&
      data["installer"]==false&&data["active_load"]==false&&data["dex_index"]==35&&
      hex?(data["chapter_readiness_digest"])&&hex?(data["dex_list_sha256"])
    maps=translate(data["maps"],ROLES) do |m|
      unless m.is_a?(Hash)&&m.keys.sort==["id","sha256","size"]&&m["id"].is_a?(Integer)&&
        m["id"].between?(7000,7999)&&pair?(m["size"])&&hex?(m["sha256"])
        next nil
      end
      {id:m["id"],size:m["size"],sha256:m["sha256"]}
    end
    return false unless maps&&maps[:center][:id]==CENTER_QA&&maps.values.map{|v|v[:id]}.uniq.size==6
    ports=translate(data["ports"],BlueGalarWedgehurstChapter::TRANSITIONS.keys) do |p|
      next nil unless p.is_a?(Hash)&&p.keys.sort==["arrive","contact","depart","facing"]&&
        pair?(p["arrive"])&&pair?(p["depart"])&&face?(p["facing"])
      contact=p["contact"] && action(p["contact"])
      next nil if p["contact"]&&!contact
      {depart:p["depart"],arrive:p["arrive"],facing:p["facing"],contact:contact}
    end
    actors=translate(data["actors"],[:sonia,:hop]){|a|action(a)}
    return false unless ports&&actors
    return false unless maps.all?{|role,m|verify_map.call(:disk,role,m[:id],m[:sha256])==true}&&
      verify_dex.call(:galar,data["dex_index"],data["dex_list_sha256"])==true
    return false if BlueGalarWedgehurstChapter.active
    @attempted=true
    attest=proc{|live,role,map_sha|
      row=maps[role]
      row&&row[:sha256]==map_sha&&verify_map.call(live,role,row[:id],map_sha)==true
    }
    bound=BlueGalarWedgehurstChapter.attach_prepared_preview!(data["chapter_readiness_digest"],
      outer_ready:outer_ready,maps:maps,transitions:ports,actors:actors,dex_index:35,dex_sha256:data["dex_list_sha256"],
      attest_map:attest,attest_dex:verify_dex,read_weald:owner_weald) do |chapter,armed|
      start_encounters.call(chapter,maps[:r01],armed)==true
    end
    @attached = (bound==true)
  rescue StandardError
    # Do not break the stock title/menu on an isolated Galar boot failure.
    false
  end

  def self.translate(data,keys)
    return nil unless data.is_a?(Hash)&&data.keys.sort==keys.map(&:to_s).sort
    out={}
    keys.each do |k|
      value=yield(data[k.to_s])
      return nil unless value
      out[k]=value
    end
    out.freeze
  end

  def self.action(row)
    return nil unless row.is_a?(Hash)&&row.keys.sort==["approach","facing","id","xy"]&&
      row["id"].is_a?(Integer)&&row["id"]>0&&pair?(row["xy"])&&pair?(row["approach"])&&face?(row["facing"])
    {id:row["id"],xy:row["xy"],approach:row["approach"],facing:row["facing"]}
  end

  def self.pair?(data); data.is_a?(Array)&&data.size==2&&data.all?{|v|v.is_a?(Integer)};end
  def self.face?(v);[2,4,6,8].include?(v);end
  def self.hex?(s);s.is_a?(String)&&s.match?(/\A[a-f0-9]{64}\z/);end
  private_class_method :translate,:action,:pair?,:face?,:hex?
end
