# Only the reviewed disposable Windows host may prepare or publish this cohort.
module BlueGalarFirstMineActivation
  FILES=%w[GalarFirstMineNative.rb GalarFirstMineStory.rb GalarFirstMineBedeOpponent.rb
           GalarFirstMineCampaignBinding.rb GalarMineReusableRope.rb GalarRoute3Optionals.rb GalarRoute3Trainers.rb GalarRoute3WildSource.rb].freeze
  IDS={"city"=>7002,"r03"=>7013,"mine"=>7026,"r04"=>7014,"turffield"=>7003}.freeze
  ROOT="FirstMine/".freeze

  def self.prepare(read:,load_source:,decode:,isolated:,world:,revision:,manifest_pin:,edition:)
    return nil unless [read,load_source,decode,isolated].all?{|p|p.is_a?(Proc)}&&isolated.call==true&&[:sword,:shield].include?(edition)
    raw=read.call(ROOT+"receipt.json")
    return nil unless pinned?(raw,manifest_pin,24000)
    r=BlueGalarRailEngineEnvelope.parse(raw)
    return nil unless r.is_a?(Hash)&&r["schema"]=="galar-g03-first-mine-activation-source-v1"&&
      r.values_at("world","map_ids","rope_item","doors","native","installer","armed")==
        [revision,IDS,"BLUE_GALAR_ESCAPE_ROPE",8,false,false,false]&&r["route3_grass"].is_a?(Hash)&&
      r["maps"].keys.sort==IDS.keys.sort&&r["source_pins"].keys.sort==FILES.sort
    scripts=FILES.to_h do |key|
      text=read.call(ROOT+key)
      return nil unless pinned?(text,r["source_pins"][key],100000)
      [key,text.freeze]
    end
    path="Data/Tilesets.rxdata"
    encoded=read.call(path)
    return nil unless pinned?(encoded,world["files"][path])
    tiles=decode.call(encoded)
    return nil unless tiles.is_a?(Array)
    bodies=IDS.to_h do |key,mid|
      body="Data/Map#{mid}.rxdata";bytes=read.call(body);pin=r["maps"][key]
      return nil unless world["files"][body]==pin&&pinned?(bytes,pin)
      d=decode.call(bytes)
      return nil unless d.is_a?(RPG::Map)&&d.events.is_a?(Hash)&&d.encounter_list.empty? && 
        d.tileset_id.is_a?(Integer)&&d.tileset_id.positive? && tiles[d.tileset_id]&&tiles[d.tileset_id].id==d.tileset_id
      tileset=tiles[d.tileset_id]
      actual={pin:pin,shape:[d.width,d.height,d.tileset_id].freeze,plane:Marshal.dump(d.data).freeze,
        collision:[tileset.passages,tileset.priorities,tileset.terrain_tags].map{|x|Marshal.dump(x).freeze}.freeze,
        events:d.events.transform_values{|e|Marshal.dump(e).freeze}.freeze}
      [mid,actual.freeze]
    end.freeze
    names=r["maps"].transform_keys(&:to_sym).freeze
    actors=r["actors"].transform_keys(&:to_sym).freeze
    attest=->(live,id,pin){
      b=bodies[id]
      b&&isolated.call==true&&live.is_a?(Game_Map)&&live.map_id==id&&b[:pin]==pin&&
        [live.width,live.height,live.tileset_id]==b[:shape]&&Marshal.dump(live.data)==b[:plane]&&live.encounter_list.empty? && 
        [live.passages,live.priorities,live.terrain_tags].map{|x|Marshal.dump(x)}==b[:collision]&&
        live.events.keys.sort==b[:events].keys.sort&&live.events.all?{|eid,e|Marshal.dump(e.instance_variable_get(:@event))==b[:events][eid]}
    }
    attempted=false
    -> {
      next false if attempted||isolated.call!=true||!defined?(BlueGalarMotostokeCeremony)||
        !BlueGalarMotostokeCeremony.active||!BlueGalarNativeActionTransit.installed?
      attempted=true
      next false unless scripts.all?{|key,src|load_source.call(key,src)==true}
      starter=BlueGalarRoute2RailBridge.method(:starter_receipt).to_proc
      gate=->(meta){meta.equal?($PokemonGlobal)&&BlueGalarMotostokeCeremony.active.r03_entry_permitted? == true}
      owner=-> {
        receipt=starter.call($PokemonGlobal)
        if $player&&receipt&&gate.call($PokemonGlobal)
          [$PokemonGlobal,$player,receipt[:owner_id],receipt[:personal_id]].freeze
        end
      }
      result=BlueGalarFirstMineCampaignBinding.mount!(revision:revision,maps:names,actors:actors,isolated:isolated,
        attest:attest,starter:starter,hop_won:gate,rope_item: :BLUE_GALAR_ESCAPE_ROPE,
        rope_authorize:BlueGalarMineReusableRope.method(:allowed_request?).to_proc,
        rope_travel:BlueGalarMineReusableRope.method(:execute!).to_proc)
      next false unless result==true
      next false unless BlueGalarRoute3Optionals.bind!(verify:->(m,_key,_event){attest.call(m,7013,names[:r03])==true})
      trainer_manifest=r["route3_trainers"]
      party=->(type,name,team,who){
        data=GameData::Trainer.try_get(type,name,0)
        data&&owner.call==who&&data.pokemon.map{|m|[m[:species],m[:level],m[:gender]]}==team
      }
      next false unless BlueGalarRoute3Trainers.bind_manifest!(manifest:trainer_manifest,
        verify_map:->(map,pin){attest.call(map,7013,pin)==true},verify_party:party)==true
      wild=BlueGalarRoute3WildSource.bind(cells:r["route3_grass"].transform_keys(&:to_sym),map_pin:names[:r03],
        verify_map:->(map,pin){attest.call(map,7013,pin)==true},
        edition:->(_meta){edition},ready:->(meta,trainer){
          who=BlueGalarFirstMineStory.active&.route3_owner
          who&&meta.equal?(who[0])&&trainer.equal?(who[1])
        })
      next false unless wild&&BlueGalarRoute2HiddenEncounters.install!(table:wild,isolated:isolated,map_id:7013)==true
      BlueGalarMineReusableRope.install!(pins:{mine:names[:mine],route3:names[:r03]},
        map_check:attest,scope:-> {BlueGalarFirstMineCampaignBinding.active},owner:owner,guard:isolated)==true
    }
  rescue StandardError
    nil
  end
  def self.pinned?(text,hash,limit=16*1024*1024)
    text.is_a?(String)&&text.bytesize.between?(1,limit)&&hash.is_a?(String)&&hash.match?(/\A[0-9a-f]{64}\z/)&&
      BlueGalarRailEngineEnvelope.sha256(text)==hash
  end
  private_class_method :pinned?
end
