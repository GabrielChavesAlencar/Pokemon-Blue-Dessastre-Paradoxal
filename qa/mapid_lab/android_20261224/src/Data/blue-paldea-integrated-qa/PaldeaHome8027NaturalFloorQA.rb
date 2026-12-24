# frozen_string_literal: true
# QA clone only. Binding requires exact ownership and pinned native map.
module PaldeaHome8027NaturalFloorQA
  MAP=8027
  WIDTH=68
  HEIGHT=21
  ROLE_VIRTUAL=297
  GRID_BEFORE="7f32f70dedc7b2aa81349e6e952bff46d63830254c3b895cfdbca340f99e2010".freeze
  GRID_AFTER="affa8a3df023fd27ce5c35f6388f359f84ee6db376081bafa76eca8702ab4aa8".freeze
  PINS={"Data/blue-paldea-opening/Map8027.rxdata"=>"40773556540642605730e396b71a3ad5584282efd447d4b703382706a7359af2","Data/blue-paldea-opening/DonorTilesets.rxdata"=>"1f0bc9ba60c716ebcfe183f43a86b3bc2ac6d8c4aad25046ac5a2265f650fdc5","Data/blue-paldea-opening/NativePort.rb"=>"c17b69ace870e1bc9d3179b5d7d4298750648588c103009db16d31878cdc2fdc"}.freeze
  RLE=[[6,9,11],[6,40,40],[6,54,56],[6,58,59],[6,62,64],[7,9,11],[7,40,41],[7,54,56],[7,58,59],[7,63,63],[8,8,18],[8,32,32],[8,40,41],[8,54,56],[8,58,61],[8,63,63],[9,8,18],[9,32,32],[9,40,41],[9,54,56],[9,58,63],[10,14,18],[10,32,32],[10,40,41],[10,50,51],[10,54,56],[10,58,64],[11,7,12],[11,14,19],[11,32,36],[11,39,40],[11,50,51],[11,54,56],[11,58,64],[12,7,8],[12,10,11],[12,32,36],[12,39,40],[12,50,51],[12,54,64],[13,11,11],[13,19,19],[13,30,36],[13,39,40],[13,44,44],[13,46,48],[13,50,51],[13,53,64],[14,19,21],[14,30,50],[14,53,64],[15,12,21],[15,30,39],[15,53,64],[16,30,39],[16,53,64],[17,30,49],[17,53,64]].freeze
  EVENTS={1=>["Cabo Poco home door [QA]",51,17,1,true,201,[0,8000,14,16,2,0]],2=>["Cabo Poco stairs [QA]",6,7,0,false,201,[0,8027,52,14,2,0]],3=>["Cabo Poco stairs [QA]",52,13,0,false,201,[0,8027,7,7,6,0]],4=>["Paldea: Mom at home [QA]",51,15,1,true,355,["PaldeaOpeningIntroCue.run(@event_id, get_character(0), :mom)"]],5=>["Paldea: bag and hat by the bed [QA]",19,12,0,false,355,["PaldeaOpeningIntroCue.run(@event_id, get_character(0), :gear)"]]}.freeze
  RESERVED=[[6,7],[7,7],[13,13],[13,14],[18,12],[19,12],[50,15],[50,16],[50,17],[51,14],[51,15],[51,16],[51,17],[51,18],[52,13],[52,14],[52,15],[52,16],[52,17]].freeze
  PROFILE="Paldea02-20261219-8f61-".freeze

  def self.deep_freeze(x)
    (x.is_a?(Hash) ? x.values : x).each {|v| deep_freeze(v)} if x.is_a?(Hash) || x.is_a?(Array)
    x.freeze
  end
  deep_freeze(RLE)
  deep_freeze(EVENTS)
  deep_freeze(RESERVED)

  def self.owned_qa?
    defined?(BlueKalosAndroidBoot) && BlueKalosAndroidBoot.owned? &&
      defined?(Paldea02::PREFIX) && Paldea02::PREFIX==PROFILE &&
      defined?(BluePocoPaldeaNative) && BluePocoPaldeaNative.active?(MAP) &&
      BluePocoPaldeaNative::INITIAL==[8027,13,13,2]
  end

  def self.valid_pins?(reader)
    PINS.all? {|name,expected|
      bytes=reader.call(name)
      bytes.is_a?(String) && BlueMapIDKalosStartSeal.crypto.sha256(bytes)==expected
    }
  end

  # Deliberately requires a trusted caller and explicit authorization. The
  # completion callback must attest native 8027 loading finished, that no
  # stale overlay will rebuild its live data, and that no private save is in use.
  def self.arm!(authorized, reader, permitted_live_clone)
    raise ArgumentError,"not authorized QA" unless authorized.equal?(true) && owned_qa?
    raise ArgumentError,"not preflighted" unless reader.respond_to?(:call) &&
      permitted_live_clone.respond_to?(:call) && valid_pins?(reader)
    Session.new(reader,permitted_live_clone)
  end

  class Session
    def initialize(reader,gate)
      @reader=reader
      @gate=gate
      @undo=nil
    end

    def signature(table)
      vals=[]
      3.times {|z| HEIGHT.times {|y| WIDTH.times {|x| vals.push(table[x,y,z])}}}
      BlueMapIDKalosStartSeal.crypto.sha256(vals.pack("v*"))
    end

    def eligible(raw,role,live)
      return false unless PaldeaHome8027NaturalFloorQA.owned_qa?
      return false unless defined?(RPG::Map) && raw.is_a?(RPG::Map) &&
        [raw.width,raw.height,raw.tileset_id]==[WIDTH,HEIGHT,ROLE_VIRTUAL]
      return false unless live.respond_to?(:map_id) && live.map_id==MAP &&
        live.instance_variable_get(:@map).equal?(raw) && @gate.call(MAP,raw,live).equal?(true)
      return false unless role && role.id==ROLE_VIRTUAL && role.tileset_name=="PaldeaApprovedGeometry8027" &&
        [role.passages[384],role.passages[385]].map {|v|v&15}==[15,0] &&
        [role.priorities[384],role.priorities[385],role.terrain_tags[384],role.terrain_tags[385]]==[0,0,0,0]
      return false unless PaldeaHome8027NaturalFloorQA.valid_pins?(@reader)
      return false unless raw.events.keys.sort==EVENTS.keys.sort
      return false unless EVENTS.all? {|id, sig|
        e=raw.events[id]
        next false unless e && [e.name,e.x,e.y]==sig[0,3] && e.pages.size==1
        p=e.pages[0]
        cmd=p.list.select {|c| [201,355].include?(c.code)}
        [p.trigger,p.through]==sig[3,2] && cmd.size==1 &&
          [cmd[0].code,cmd[0].parameters]==sig[5,2]
      }
      targets={}
      RLE.each {|y,l,r| (l..r).each {|x|targets[[x,y]]=true}}
      return false unless live.events && live.events.values.none? {|e|targets[[e.x,e.y]]}
      true
    rescue StandardError,ScriptError
      false
    end

    def apply!(raw,role,live)
      return :refused unless eligible(raw,role,live)
      table=raw.data
      old=signature(table)
      return :already_open if old==GRID_AFTER
      return :preimage_mismatch unless old==GRID_BEFORE
      change!(table,384,385,GRID_BEFORE,GRID_AFTER)
      @undo=[raw,table]
      :opened
    end

    def rollback!(raw,role,live)
      return :no_receipt unless @undo && @undo[0].equal?(raw) && @undo[1].equal?(raw.data)
      return :refused unless eligible(raw,role,live) && signature(raw.data)==GRID_AFTER
      change!(raw.data,385,384,GRID_AFTER,GRID_BEFORE)
      @undo=nil
      :reverted
    end

    private

    def change!(table,before,after,old_sig,new_sig)
      attempted=[]
      begin
        RLE.each {|y,l,r|
          (l..r).each {|x|
            raise "house cell changed" unless [table[x,y,0],table[x,y,1],table[x,y,2]]==[before,0,0]
            attempted.push([x,y])
            table[x,y,0]=after
          }
        }
        raise "house write readback mismatch" unless signature(table)==new_sig
      rescue StandardError,ScriptError
        attempted.reverse_each {|x,y|table[x,y,0]=before}
        raise "house rollback readback mismatch" unless signature(table)==old_sig
        raise
      end
    end
  end
end

# Hook after native setup; preserve the native signed source file and events.
module PaldeaHome8027NaturalFloorQA
  PATH_MARKER="Data/blue-paldea-disposable/copy.marker".freeze
  MARKER="41f895d8ef4bf390165c638e26b4d643e3bbb7eb9977ecfe".freeze
  def self.clone_marker?
    owned_qa? && File.file?(PATH_MARKER) && !File.symlink?(PATH_MARKER) &&
      File.binread(PATH_MARKER).strip==MARKER
  end
  def self.apply_live!(live)
    return unless @enabled && live.is_a?(Game_Map) && live.map_id==MAP && clone_marker?
    raw=live.instance_variable_get(:@map)
    BluePocoPaldeaNative.with_scope(MAP) do
      role=$data_tilesets[ROLE_VIRTUAL]
      result=@session.apply!(raw,role,live)
      Paldea02.note("PALDEA_HOME_8027_COLLISION #{result}") unless result==:already_open
    end
  rescue StandardError,ScriptError=>e
    Paldea02.fail_at("PALDEA_HOME_8027_COLLISION_SKIPPED",e)
  end
  module SetupAfter
    def setup(id,*args,&block)
      result=super
      PaldeaHome8027NaturalFloorQA.apply_live!(self) if id==PaldeaHome8027NaturalFloorQA::MAP
      result
    end
  end
  module CachedMap
    def load_map(*args,**kwargs,&block)
      result=super
      if $map_factory.is_a?(PokemonMapFactory)
        $map_factory.maps.each {|live| PaldeaHome8027NaturalFloorQA.apply_live!(live)}
      end
      result
    end
  end
  def self.bind!
    return false unless clone_marker? && defined?(Game_Map) && defined?(PokemonMapFactory)
    reader=proc {|path| File.binread(path) if PINS.key?(path) && File.file?(path) && !File.symlink?(path)}
    gate=proc {|id,raw,live| id==MAP && clone_marker? && live.instance_variable_get(:@map).equal?(raw)}
    @session=arm!(true,reader,gate)
    @enabled=true
    Game_Map.prepend(SetupAfter) unless Game_Map.ancestors.include?(SetupAfter)
    Game.singleton_class.prepend(CachedMap) unless Game.singleton_class.ancestors.include?(CachedMap)
    Paldea02.note("PALDEA_HOME_8027_COLLISION_READY 294")
    true
  rescue StandardError,ScriptError=>e
    @enabled=false
    Paldea02.fail_at("PALDEA_HOME_8027_COLLISION_BIND_SKIPPED",e)
    false
  end
end
PaldeaHome8027NaturalFloorQA.bind!
