# frozen_string_literal: true
# Independent Android QA delta: flat east-side grass of Poco Path, after prologue.
module PaldeaOpenPocoPathEastField8028QA
  MAP=8028
  SIZE=[52,67].freeze
  PLAN=(49..59).flat_map { |y| (31..37).map { |x| [x,y].freeze } }.freeze
  ANCHORS=[[30,49],[30,54],[30,59]].freeze
  PINS={
    "Data/blue-paldea-opening/Map8028.rxdata"=>"a27fb471bd53fb6ff456e805ca0eac5362b4bf9e8d46e93d372379db3b289a52",
    "Data/blue-paldea-opening/Story.rb"=>"3ef58d2e35052f84f60412bf0049b9903c16038fcf53ef588b1ca23780e1ce95",
    "Data/blue-paldea-integrated-qa/PaldeaFreeWalkPocoPathR27QA.rb"=>"e8511ffcb2fea42b8d3a5c6ac1e9f649492614733fa2ba36655c96e84f3271af",
    "Data/blue-paldea-integrated-qa/Event8028-14.rxdata"=>"bdc78fe93de0619e5d5586a5c281731025aeaeb99922990020985dc1b009e529",
    "Data/blue-paldea-integrated-qa/Event8028-15.rxdata"=>"cf5bc290295ed66f1f619e821e1ba4501fa616df620ebf1493e43c791150e7b1",
    "Graphics/Pictures/PaldeaApproved8028/013.png"=>"a6bbd77bbedbc0ff2de7545e050b1ce15cc5728b94f270d0e3dbf066309b3cfb",
    "Graphics/Pictures/PaldeaApproved8028/014.png"=>"a2b52b66815c17c3f937e4b6d21cb02d480df5a4b83ce15f5dcf9b8c2b87481c"
  }.freeze
  P29_CELLS=[[9,43],[9,44],[10,43],[10,44],[10,45],[11,42],[11,43],[11,44],[11,45],[11,46],[12,41],[12,42],[12,43],[12,44],[12,45],[12,46],[12,47],[12,49],[12,50],[13,41],[13,42],[13,43],[13,44],[13,45],[13,46],[13,47],[13,48],[13,49],[13,50],[13,51],[14,41],[14,42],[14,43],[14,44],[14,45],[14,46],[14,47],[14,48],[14,49],[14,50],[15,42],[15,43],[15,44],[15,45],[15,48],[16,41],[16,42],[16,43],[16,44],[16,45],[16,46],[17,41],[17,42],[17,43],[17,44],[18,41],[18,42]].map(&:freeze).freeze
  P29_ANCHORS=[[12,40],[13,40],[14,40],[16,40],[17,40],[18,40]].map(&:freeze).freeze
  P29_RIM=[[8,43],[8,44],[9,42],[9,45],[10,42],[10,46],[11,41],[11,47],[11,49],[11,50],[12,48],[12,51],[13,52],[14,51],[15,41],[15,46],[15,47],[15,49],[15,50],[16,47],[16,48],[17,45],[17,46],[18,43],[18,44],[19,41],[19,42]].map(&:freeze).freeze
  CLOSED=[384,0,0].freeze
  OPEN=[385,0,0].freeze
  @bound=false
  def self.cells(raw, pts)
    pts.map { |x,y| [raw.data[x,y,0],raw.data[x,y,1],raw.data[x,y,2]] }
  end
  def self.known_base?
    defined?(PaldeaFreeWalkPocoPath8028QA) && PaldeaFreeWalkPocoPath8028QA.clone? &&
      PaldeaFreeWalkPocoPath8028QA.instance_variable_get(:@verified).is_a?(Hash) &&
      PaldeaFreeWalkPocoPath8028QA.instance_variable_get(:@verified)[MAP]==true
  end
  def self.p29(raw,live,done)
    targets=cells(raw,P29_CELLS)
    return true if !done && targets.all?{|a| a==CLOSED}
    occupied=raw.events.values
    occupied=occupied+live.events.values if live
    okay=occupied.none?{|o| P29_CELLS.include?([o.x,o.y])} &&
      cells(raw,P29_RIM).all?{|a| a==CLOSED}
    return false unless okay
    if done
      return false unless cells(raw,P29_ANCHORS).all?{|a| a==OPEN}
      return true if targets.all?{|a| a==OPEN}
    end
    previous=done ? CLOSED : OPEN
    return false unless targets.all?{|a| a==previous}
    return false if !done && live && $game_map==live && $game_player &&
      P29_CELLS.include?([$game_player.x,$game_player.y])
    writes=[]
    begin
      P29_CELLS.each do |x,y|
        raw.data[x,y,0]=done ? 385 : 384
        writes << [x,y]
      end
    rescue StandardError,ScriptError
      writes.reverse_each{|x,y| raw.data[x,y,0]=previous[0]}
      raise
    end
    Paldea02.note("PALDEA_ATLAS_POCO_PATH_P29 map=8028 tiles=57 enabled=#{done}")
    true
  end
  def self.apply(id,raw,role,live=nil)
    return false unless @bound && id==MAP && known_base? && raw.is_a?(RPG::Map) &&
      [raw.width,raw.height]==SIZE && raw.events.is_a?(Hash) && role &&
      (role.passages[384]&15)==15 && (role.passages[385]&15)==0 &&
      role.priorities[384]==0 && role.priorities[385]==0 &&
      role.terrain_tags[384]==0 && role.terrain_tags[385]==0
    return false if raw.events.each_value.any? { |ev| PLAN.include?([ev.x,ev.y]) }
    now=cells(raw, PLAN)
    done=PaldeaFreeWalkPocoPath8028QA.finished?(MAP)
    if done
      return false unless cells(raw, ANCHORS).all? { |t| t==OPEN }
      if now.all? { |t| t==OPEN }
        p29(raw,live,true)
        return true
      end
      return false unless now.all? { |t| t==CLOSED }
    else
      # A cached QA map may carry a complete prior delta. Only the exact
      # full 77-tile signature can be restored; refuse mixed/foreign layouts.
      p29(raw,live,false)
      return false unless now.all? { |t| t==OPEN }
    end
    changed=[]
    replacement=done ? 385 : 384
    begin
      PLAN.each do |x,y|
        changed << [x,y]
        raw.data[x,y,0]=replacement
      end
    rescue StandardError,ScriptError
      before=done ? 384 : 385
      changed.each { |x,y| raw.data[x,y,0]=before }
      raise
    end
    Paldea02.note("PALDEA_POCO_EAST_FIELD map=8028 tiles=#{PLAN.size} enabled=#{done}")
    p29(raw,live,true) if done
    done
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_POCO_EAST_FIELD_SKIPPED",e)
    false
  end
  module LoadCached
    def load_map(*a,**kw,&blk)
      result=super
      if $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each do |live|
          next unless live.is_a?(Game_Map) && live.map_id==PaldeaOpenPocoPathEastField8028QA::MAP
          PaldeaOpenPocoPathEastField8028QA.apply(live.map_id,live.instance_variable_get(:@map),live,live)
        end
      end
      result
    end
  end
  def self.bind!
    return false unless known_base?
    return true if @bound
    crypto=BlueMapIDKalosStartSeal.crypto
    PINS.each { |path,sha| PaldeaAndroidDisposableProfile.verify!(path,sha,crypto,2_000_000) }
    EventHandlers.add(:on_game_map_setup,:paldea_qa_poco_east_field_8028,
      proc { |id,map,role| apply(id,map,role) })
    Game.singleton_class.prepend(LoadCached)
    @bound=true
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_POCO_EAST_FIELD_BIND_SKIPPED",e)
    false
  end
end
PaldeaOpenPocoPathEastField8028QA.bind!
