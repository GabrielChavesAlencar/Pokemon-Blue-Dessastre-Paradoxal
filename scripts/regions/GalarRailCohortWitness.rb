# Attestation for four signed railway roles from the isolated cohort build.
# This never activates FirstRailJourney and will not assign production IDs.
require "digest"
require "json"

module BlueGalarRailCohortWitness
  ROLE={city:[7001,56,47],wedgehurst_hall:[7023,27,17],wild_hall:[7099,29,17],
        meetup:[7038,24,20]}.transform_values(&:freeze).freeze
  EVENTS={city:[2,7241,7243,7251,7300],wedgehurst_hall:[7301,7302],
          wild_hall:[7303,7304],meetup:[7305]}.transform_values(&:freeze).freeze

  def self.prepare(receipt:,receipt_sha:,read:,decode:)
    return nil unless receipt.is_a?(String)&&receipt.bytesize.between?(1,30000)&&
      hash?(receipt_sha)&&Digest::SHA256.hexdigest(receipt)==receipt_sha&&
      read.is_a?(Proc)&&decode.is_a?(Proc)&&defined?(RPG::Map)
    r=JSON.parse(receipt)
    return nil unless r["schema"]=="mapid-galar-g02-rail-combined-scratch-v1"&&
      r.values_at("mounted","installer","cold_start_native","activation_permitted")==[false,false,false,false]&&
      r["wild_hall_production_id"].nil?&&r["wild_hall_qa_only"]==7099&&hash?(r["journey_digest"])&&
      r["maps"].is_a?(Hash)&&r["maps"].keys.sort==ROLE.keys.map(&:to_s).sort&&r["files"].is_a?(Hash)&&
      r["roles"].is_a?(Hash)&&r["roles"].keys.sort==(ROLE.keys-[:city]).map(&:to_s).sort
    load_bound=->(path){
      pin=r["files"][path]
      b=hash?(pin) ? read.call(path) : nil
      b if b.is_a?(String)&&b.bytesize.between?(1,16*1024*1024)&&Digest::SHA256.hexdigest(b)==pin
    }
    tiles_raw=load_bound.call("Data/Tilesets.rxdata")
    return nil unless tiles_raw
    tiles=decode.call(tiles_raw)
    return nil unless tiles.is_a?(Array)
    seen={}
    proofs=ROLE.to_h do |key,(id,w,h)|
      path="Data/Map#{id}.rxdata"
      map_row=r["maps"][key.to_s]
      b=load_bound.call(path)
      return nil unless b&&map_row=={"id"=>id,"size"=>[w,h],"sha256"=>r["files"][path]}
      m=decode.call(b)
      return nil unless m.is_a?(RPG::Map)&&[m.width,m.height]==[w,h]&&m.encounter_list.empty?&&
        m.events.is_a?(Hash)&&m.events.keys.sort==EVENTS.fetch(key)&&
        m.tileset_id.is_a?(Integer)&&m.tileset_id.positive?&&!seen[m.tileset_id]
      seen[m.tileset_id]=true
      t=tiles[m.tileset_id]
      return nil unless t&&t.id==m.tileset_id
      if key!=:city
        role=r["roles"][key.to_s]
        name=t.tileset_name
        return nil unless name.is_a?(String)&&name.match?(/\AQA_Galar[A-Za-z0-9_]+\z/)
        atlas="Graphics/Tilesets/#{name}.png"
        return nil unless role=={"id"=>id,"tileset"=>t.id,"atlas"=>atlas,"atlas_sha256"=>r["files"][atlas]}&&
          load_bound.call(atlas)
      end
      [key,{id:id,size:[w,h].freeze,pin:map_row.fetch("sha256").freeze,slot:t.id,
        plane:dump(m.data),collision:[t.passages,t.priorities,t.terrain_tags].map{|v|dump(v)}.freeze,
        events:m.events.transform_values{|event|dump(event)}.freeze}.freeze]
    end.freeze
    verify=->(map,key,pin){
      begin
      row=proofs[key]
      next false unless row&&row[:pin]==pin&&defined?(Game_Map)&&map.is_a?(Game_Map)&&
        [map.map_id,map.width,map.height]==[row[:id],*row[:size]]&&map.tileset_id==row[:slot]&&
        map.encounter_list.empty?&&dump(map.data)==row[:plane]&&map.events.keys.sort==row[:events].keys.sort&&
        [map.passages,map.priorities,map.terrain_tags].map{|v|dump(v)}==row[:collision]
      map.events.all?{|id,event|dump(event.instance_variable_get(:@event))==row[:events][id]}
      rescue StandardError
        false
      end
    }
    maps=proofs.transform_values{|p|{id:p[:id],size:p[:size],sha256:p[:pin]}.freeze}.freeze
    {maps:maps,attest:verify,digest:r["journey_digest"].freeze}.freeze
  rescue StandardError
    nil
  end

  def self.hash?(s);s.is_a?(String)&&s.match?(/\A[a-f0-9]{64}\z/);end
  def self.dump(v);Marshal.dump(v).freeze;end
  private_class_method :hash?,:dump
end
