# frozen_string_literal: true
# Reversible data-only terrain experiment. Never activate outside the owned QA clone.
module PaldeaOpenSouthernGroundQA
  TABLES={
    8013=>[69,52,[[1,1,34],[1,38,52],[1,59,67],[2,1,27],[2,31,34],[2,38,52],[2,59,67],[3,1,4],[3,6,6],[3,10,27],[3,31,34],[3,38,53],[3,58,67],[4,1,6],[4,9,24],[4,27,27],[4,31,31],[4,34,38],[4,41,53],[4,58,67],[5,1,6],[5,10,20],[5,22,26],[5,31,31],[5,35,38],[5,45,67],[6,1,6],[6,12,16],[6,18,24],[6,26,26],[6,29,31],[6,35,43],[6,46,47],[6,50,67],[7,1,6],[7,9,9],[7,13,15],[7,19,23],[7,29,31],[7,34,43],[7,49,67],[8,1,6],[8,9,9],[8,15,15],[8,19,19],[8,22,23],[8,29,30],[8,33,40],[8,52,67],[9,1,5],[9,9,9],[9,22,23],[9,33,40],[9,52,67],[10,1,5],[10,9,12],[10,22,26],[10,33,40],[10,44,48],[10,52,52],[10,54,67],[11,1,6],[11,9,12],[11,23,26],[11,33,40],[11,43,44],[11,47,48],[11,52,52],[11,55,67],[12,1,15],[12,19,20],[12,26,26],[12,30,43],[12,50,52],[12,55,67],[13,1,3],[13,10,15],[13,19,20],[13,27,28],[13,30,43],[13,50,53],[13,55,67],[14,1,8],[14,13,20],[14,27,27],[14,30,43],[14,50,53],[14,58,67],[15,1,11],[15,15,23],[15,27,27],[15,31,45],[15,50,52],[15,56,56],[15,60,67],[16,1,3],[16,6,13],[16,16,24],[16,27,27],[16,31,44],[16,48,52],[16,56,58],[16,64,67],[17,1,2],[17,6,14],[17,17,19],[17,22,23],[17,27,44],[17,48,48],[17,51,51],[17,54,59],[18,1,2],[18,6,15],[18,18,19],[18,23,23],[18,27,32],[18,35,44],[18,51,51],[18,54,60],[19,1,14],[19,18,19],[19,23,23],[19,27,31],[19,35,47],[19,55,55],[19,58,58],[20,1,13],[20,18,19],[20,23,31],[20,35,47],[20,54,55],[20,61,61],[21,1,13],[21,19,31],[21,35,50],[21,54,55],[21,61,62],[22,1,3],[22,6,13],[22,19,36],[22,39,50],[22,54,55],[22,58,63],[23,1,2],[23,7,16],[23,19,36],[23,40,50],[23,54,63],[24,1,2],[24,7,13],[24,18,36],[24,40,64],[25,1,3],[25,6,13],[25,18,36],[25,39,64],[26,1,13],[26,34,62],[27,1,4],[27,7,16],[27,34,62],[28,1,4],[28,7,9],[28,12,17],[28,34,45],[28,48,62],[29,1,3],[29,8,8],[29,15,17],[29,34,45],[29,48,65],[30,1,4],[30,7,8],[30,15,17],[30,32,45],[30,48,50],[30,52,52],[30,66,67],[31,1,9],[31,15,30],[31,34,45],[31,48,48],[31,54,66],[32,1,11],[32,15,31],[32,35,48],[32,50,66],[33,1,31],[33,33,33],[33,37,46],[33,50,61],[33,64,66],[34,1,35],[34,38,46],[34,53,57],[34,60,60],[34,64,66],[35,1,36],[35,41,46],[35,53,56],[35,60,60],[35,64,67],[36,1,38],[36,53,56],[36,60,60],[36,65,67],[37,1,7],[37,12,57],[37,61,67],[38,1,8],[38,12,21],[38,24,31],[38,34,42],[38,45,48],[38,50,57],[38,61,67],[39,1,8],[39,12,16],[39,19,20],[39,24,25],[39,27,29],[39,31,31],[39,35,42],[39,46,47],[39,51,57],[39,61,67],[40,1,8],[40,12,16],[40,20,20],[40,24,24],[40,28,28],[40,35,42],[40,46,47],[40,51,57],[40,61,67],[41,1,16],[41,20,21],[41,24,24],[41,28,28],[41,34,42],[41,45,47],[41,51,55],[41,59,62],[41,64,67],[42,1,16],[42,19,24],[42,28,28],[42,32,33],[42,37,39],[42,43,55],[42,59,67],[43,1,33],[43,37,39],[43,43,49],[43,52,56],[43,60,67],[44,1,22],[44,24,28],[44,31,33],[44,43,49],[44,53,56],[44,60,67],[45,1,22],[45,25,28],[45,40,47],[45,49,49],[45,53,67],[46,1,23],[46,25,28],[46,40,44],[46,46,46],[46,53,67],[47,1,24],[47,27,28],[47,31,31],[47,43,43],[47,50,67],[48,1,26],[48,30,31],[48,43,43],[48,50,57],[48,62,67],[49,1,34],[49,43,43],[49,47,54],[49,59,67],[50,1,32],[50,43,48],[50,55,67]]].freeze,
    8014=>[68,48,[[1,1,5],[1,12,66],[2,1,4],[2,12,66],[3,1,3],[3,11,25],[3,28,29],[3,33,66],[4,1,2],[4,11,24],[4,28,29],[4,33,66],[5,1,2],[5,11,24],[5,28,29],[5,33,66],[6,1,3],[6,11,25],[6,28,29],[6,33,66],[7,1,66],[8,1,66],[9,1,35],[9,39,66],[10,1,35],[10,39,39],[10,45,66],[11,1,35],[11,39,39],[11,45,66],[12,1,35],[12,39,39],[12,45,66],[13,1,41],[13,44,66],[14,1,34],[14,39,41],[14,43,66],[15,1,30],[15,36,37],[15,40,41],[15,43,66],[16,1,28],[16,32,38],[16,43,66],[17,1,27],[17,30,39],[17,42,66],[18,1,26],[18,29,40],[18,45,59],[18,62,66],[19,1,25],[19,28,43],[19,46,57],[19,61,66],[20,1,17],[20,24,25],[20,27,44],[20,59,59],[20,61,66],[21,1,17],[21,27,49],[21,55,66],[22,2,17],[22,25,50],[22,52,66],[23,2,15],[23,25,59],[23,61,66],[24,3,14],[24,17,58],[24,62,66],[25,5,14],[25,16,35],[25,37,58],[25,62,62],[25,65,66],[26,3,3],[26,16,34],[26,38,58],[26,62,66],[27,4,34],[27,38,66],[28,4,34],[28,38,66],[29,5,66],[30,6,66],[31,7,66],[32,7,66],[33,7,8],[33,13,66],[34,5,10],[34,15,66],[35,5,13],[35,17,66],[36,4,14],[36,19,66],[37,3,15],[37,20,66],[38,1,17],[38,20,66],[39,1,20],[39,22,66],[40,1,20],[40,23,66],[41,1,21],[41,24,66],[42,1,22],[42,26,66],[43,1,24],[43,28,66],[44,1,25],[44,29,66],[45,1,26],[45,30,66],[46,1,28],[46,32,66]]].freeze,
  }.freeze
  VERIFIED={
    "Data/blue-paldea-opening/Map8013.rxdata"=>"38cd8c5f0c66a03da707162e747d1bb219ef61a88ee15a413ea3328b52d512d0",
    "Data/blue-paldea-opening/Map8014.rxdata"=>"8b8b05425be11f36cef1a190e3d78fc67c303f8ed9edbb6185863eb658dd41b6",
  }.freeze
  def self.owned?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX=="Paldea02-20261219-8f61-"
  end

  KLAWF_MAP_PATH="Data/blue-paldea-opening/Map8014.rxdata".freeze
  KLAWF_CODE_PATH="Data/blue-paldea-integrated-qa/KlawfAndroidPhysicalQA.rb".freeze
  KLAWF_CODE_PIN="05e461b9f23d86cd67b87beca344ad1e0939b46e7018801832c0f7c58a771ab3".freeze
  KLAWF_DONOR_PATH="Data/blue-paldea-integrated-qa/KlawfChamberDonor8014.rxdata".freeze
  KLAWF_DONOR_PIN="3f48829130956fa504abac082c1b8d3be0f8dd7749680a9001d5786a709c9e05".freeze
  KLAWF_DONOR_EVENTS={
    2=>[33, 14, "Paldea: Klawf at the southern cliffs [QA]"].freeze,
    3=>[42, 17, "Paldea: Klawf and Arven at the den [QA]"].freeze,
    4=>[42, 12, "Paldea: mouth of Klawf's den [QA]"].freeze,
    5=>[86, 19, "Paldea: return from Klawf's den [QA]"].freeze,
    6=>[88, 11, "Paldea: Arven shares the Sweet Herba Mystica [QA]"].freeze,
  }.freeze

  def self.refuse(mid,reason)
    Paldea02.note("OPEN_GROUND_SOUTH_REFUSED map=#{mid} #{reason}")
    false
  end

  def self.event_matches?(event,id,spec)
    event.is_a?(RPG::Event) && [event.id,event.x,event.y,event.name]==[id,*spec]
  end

  def self.validate_role?(role)
    role && (role.passages[384]&15)==15 && (role.passages[385]&15)==0 &&
      role.terrain_tags[384]==0 && role.terrain_tags[385]==0 &&
      role.priorities[384]==0 && role.priorities[385]==0
  end

  def self.prepare_klawf!(crypto)
    @klawf=nil
    return refuse(8014,"klawf_not_bound") unless defined?(PaldeaKlawfAndroidChamberQA::Override) &&
      BluePocoPaldeaNative.singleton_class.ancestors.include?(PaldeaKlawfAndroidChamberQA::Override) &&
      BluePocoPaldeaNative.active?(8014) && BluePocoPaldeaNative.dimensions(8014)==[136,48] &&
      BluePocoPaldeaNative::SLOT.fetch(8014)==296
    PaldeaAndroidDisposableProfile.verify!(KLAWF_CODE_PATH,KLAWF_CODE_PIN,crypto,40_000)
    base=Marshal.load(PaldeaAndroidDisposableProfile.verify!(KLAWF_MAP_PATH,VERIFIED.fetch(KLAWF_MAP_PATH),crypto,4_000_000))
    den=Marshal.load(PaldeaAndroidDisposableProfile.verify!(KLAWF_DONOR_PATH,KLAWF_DONOR_PIN,crypto,1_000_000))
    return refuse(8014,"klawf_sealed_shape") unless base.is_a?(RPG::Map) && den.is_a?(RPG::Map) &&
      [base.width,base.height,base.tileset_id]==[68,48,38] && [den.width,den.height]==[136,48] &&
      base.events.is_a?(Hash) && den.events.is_a?(Hash) && base.events.keys.sort==[1,7] &&
      KLAWF_DONOR_EVENTS.all? { |id,spec| event_matches?(den.events[id],id,spec) }
    owners=base.events.transform_values { |ev| [ev.x,ev.y,ev.name].freeze }.merge(KLAWF_DONOR_EVENTS).freeze
    authorised={}
    TABLES.fetch(8014)[2].each do |y,a,b|
      return refuse(8014,"span_outside_original") unless y.between?(1,46) && a.between?(1,66) && b.between?(a,66)
      (a..b).each do |x|
        return refuse(8014,"span_not_dry_candidate x=#{x} y=#{y}") unless
          base.data[x,y,0]==384 && base.data[x,y,1]==0 && base.data[x,y,2]==0
        authorised[y*68+x]=true
      end
    end
    @klawf=[base.data,den.data,owners,authorised.freeze].freeze
    Paldea02.note("OPEN_GROUND_SOUTH_KLAWF_READY map=8014 outdoor=68x48 merged=136x48")
    true
  rescue StandardError,ScriptError=>e
    @klawf=nil
    Paldea02.fail_at("OPEN_GROUND_SOUTH_KLAWF_PROOF_FAILED",e)
    false
  end

  def self.exact_klawf?(raw,role)
    return refuse(8014,"klawf_proof_unavailable") unless @klawf
    return refuse(8014,"klawf_shape") unless raw.is_a?(RPG::Map) &&
      [raw.width,raw.height,raw.tileset_id]==[136,48,296] && raw.events.is_a?(Hash) && raw.data.is_a?(Table)
    role_id=role.is_a?(RPG::Tileset) ? role.id : (role.is_a?(Game_Map) ? role.tileset_id : nil)
    return refuse(8014,"klawf_role") unless role_id==296 && role.tileset_name=="PaldeaApprovedGeometry8014" && validate_role?(role)
    base,den,owners,authorised=@klawf
    owners.each do |id,spec|
      return refuse(8014,"klawf_event eid=#{id}") unless event_matches?(raw.events[id],id,spec)
    end
    data=raw.data
    (0...48).each do |y|
      (0...136).each do |x|
        outdoor=x<68
        expected_data=outdoor ? base : den
        (0...3).each do |z|
          expected=expected_data[x,y,z]
          actual=data[x,y,z]
          next if actual==expected
          next if outdoor && z==0 && expected==384 && actual==385 && authorised[y*68+x]
          return refuse(8014,"klawf_tile x=#{x} y=#{y} z=#{z}")
        end
      end
    end
    true
  end

  def self.patch(mid,raw,role,live=nil)
    row=TABLES[mid]
    return false unless @enabled && row && owned? && PaldeaIntegrated.approved?(mid)
    if mid==8014
      return false unless exact_klawf?(raw,role)
    elsif !(raw.is_a?(RPG::Map) && [raw.width,raw.height]==row.take(2) && raw.events.is_a?(Hash) &&
      validate_role?(role))
      return refuse(mid,"geometry_or_role")
    end
    excluded={}
    raw.events.each_value{|ev| excluded[[ev.x,ev.y]]=true}
    if live
      live.events.each_value{|ev| excluded[[ev.x,ev.y]]=true}
    end
    w,h,spans=row
    table=raw.data
    change=[]
    spans.each do |y,left,right|
      return false unless y>0 && y<h-1 && left>0 && left<=right && right<w-1
      (left..right).each do |x|
        # Preserve NPC occupancy, entrance tiles, overlays and every non-384 tile.
        next if excluded[[x,y]]
        next unless table[x,y,0]==384 && table[x,y,1]==0 && table[x,y,2]==0
        change << [x,y]
      end
    end
    finished=[]
    begin
      change.each do |x,y|
        table[x,y,0]=385
        finished << [x,y]
      end
    rescue StandardError
      finished.reverse_each{|x,y| table[x,y,0]=384}
      raise
    end
    Paldea02.note("OPEN_GROUND_SOUTH #{live ? 'CONTINUE' : 'FRESH'} map=#{mid} opened=#{finished.length}") unless finished.empty?
    true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("OPEN_GROUND_SOUTH_EXCEPTION",e)
    false
  end

  module CachedMap
    def load_map(*args,**kwargs,&block)
      ret=super
      if PaldeaOpenSouthernGroundQA.owned? && $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && PaldeaOpenSouthernGroundQA::TABLES.key?(live.map_id)
          PaldeaOpenSouthernGroundQA.patch(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      ret
    end
  end

  def self.bind!
    return false unless owned?
    crypto=BlueMapIDKalosStartSeal.crypto
    VERIFIED.each{|file,pin| PaldeaAndroidDisposableProfile.verify!(file,pin,crypto,4_000_000)}
    @enabled=true
    prepare_klawf!(crypto)
    EventHandlers.add(:on_game_map_setup,:paldea_open_southern_ground_qa,
      proc{|id,raw,role| PaldeaOpenSouthernGroundQA.patch(id,raw,role)})
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("OPEN_GROUND_SOUTH_READY maps=8013,8014")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("OPEN_GROUND_SOUTH_DISABLED",e)
    false
  end
end
PaldeaOpenSouthernGroundQA.bind!
