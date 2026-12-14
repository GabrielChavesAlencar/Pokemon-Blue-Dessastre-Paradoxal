# Compose the first Mine's already-authored events with the shared native
# transfer observer. A signed Windows host supplies the five exact map hashes.
module BlueGalarFirstMineCampaignBinding
  PINS={}.freeze
  STORE=:@blue_galar_first_mine_walk_v1
  STEPS={motostoke_to_r03:[0,1],r03_to_motostoke:[1,0],r03_to_mine:[1,2],mine_to_r03:[2,0],
    mine_to_r04:[2,3],r04_to_mine:[3,0],r04_to_turffield:[3,4],turffield_to_r04:[4,0]}
      .transform_values(&:freeze).freeze

  def self.mount!(revision:,maps:,actors:,isolated:,attest:,starter:,hop_won:,battle:nil,rope_item:,rope_authorize:,rope_travel:)
    return false if @active||!PINS.key?(revision)||![isolated,attest,starter,hop_won,rope_authorize,rope_travel]
      .all?{|fn|fn.is_a?(Proc)}||(battle&&!battle.is_a?(Proc))||isolated.call!=true||!maps.is_a?(Hash)||!actors.is_a?(Hash)||
      maps.keys.sort!=BlueGalarFirstMineNative::MAPS.keys.sort||actors.keys.sort!=BlueGalarFirstMineNative::ACTORS.keys.sort||
      !maps.values.all?{|p|p.is_a?(String)&&p.match?(/\A[0-9a-f]{64}\z/)}
    return false unless actors.values.all?{|r|r.is_a?(Array)&&r.length==3&&r.first(2).all?{|xy|
      xy.is_a?(Array)&&xy.size==2&&xy.all?{|x|x.is_a?(Integer)&&x>=0}}&&[2,4,6,8].include?(r[2])}
    lines=[*maps.sort.map{|k,p|[k,p].join(",")},*actors.sort.map{|k,row|[k,*row.flatten].join(",")}]
    return false unless BlueGalarRailEngineEnvelope.sha256("galar:first-mine:campaign:v1\n"+lines.join("\n"))==PINS[revision]
    instance=Scope.new(revision,maps,actors,isolated,attest,starter,hop_won,battle,rope_authorize,rope_travel)
    return false unless instance.bind(rope_item)==true
    @active=instance
    true
  end
  def self.active;@active;end

  class Scope
    def initialize(revision,maps,actors,isolated,attest,starter,hop,battle,rope_auth,rope_travel)
      @revision=revision.dup.freeze
      @maps=maps.transform_values{|p|p.dup.freeze}.freeze
      @actors=actors.to_h{|k,r|[k,[r[0].dup.freeze,r[1].dup.freeze,r[2]].freeze]}.freeze
      @isolated,@attest,@starter,@hop,@battle,@rope_auth,@rope_travel=isolated,attest,starter,hop,battle,rope_auth,rope_travel
    end
    def bind(item)
      return false unless BlueGalarNativeActionTransit.installed?
      pins={route3:@maps[:r03],mine:@maps[:mine],route4:@maps[:r04]}
      @story=BlueGalarFirstMineStory.configure!(pins:pins,rope_item:item,verify:method(:evidence).to_proc,
        starter:@starter,hop_won:@hop,travel:@rope_travel)
      return false unless @story
      if !@battle
        @battle=BlueGalarFirstMineBedeOpponent.bind(verify_contact:method(:bede_contact?).to_proc,
          verify_owner:->(identity){owner==identity})
        return false unless @battle
      end
      return false unless BlueGalarNativeActionTransit.configure!(scope: :first_mine,cohort:@revision,
        verify:method(:step_proof).to_proc,accepted:method(:accepted).to_proc)==true
      BlueGalarFirstMineNative.configure!(pins:@maps,owner:method(:owner).to_proc,
        maps:method(:verify_map).to_proc,approved_actors:@actors,precondition:method(:permitted).to_proc,
        arm_transfer:->(ticket){BlueGalarNativeActionTransit.arm(:first_mine,ticket)},on_contact:method(:contact).to_proc)
      @ready=true
    end
    def rope_available?
      who=owner
      who&&(rank(who)||-1)>=2&&$game_map&&verify_map($game_map,:mine,@maps[:mine])&&@story.rope_available? == true
    end
    def rope?(native_request)
      who=owner
      return false unless who&&(rank(who)||-1)>=2&&$game_map&&verify_map($game_map,:mine,@maps[:mine])&&
        @rope_auth.call(native_request,who)==true
      with_receipt(:escape_rope,who,native_request:native_request){|r|@story.use_rope(r)}
    end

    private
    def owner
      return nil unless @ready==true&&@isolated.call==true&&$PokemonGlobal&&$player&&@hop.call($PokemonGlobal)==true
      t=@starter.call($PokemonGlobal)
      return nil unless t.is_a?(Hash)&&t[:owner_id]==$player.id&&t[:personal_id].is_a?(Integer)
      [$PokemonGlobal,$player,t[:owner_id],t[:personal_id]].freeze
    end
    def rank(who)
      raw=who[0].instance_variable_get(STORE)
      return 0 unless who[0].instance_variable_defined?(STORE)
      return nil unless raw.is_a?(Array)&&raw.size==4&&raw[0,3]==[1,who[2],who[3]]&&
        raw[3].is_a?(Integer)&&raw[3].between?(1,4)
      raw[3]
    end
    def verify_map(map,key,h)
      @isolated.call==true&&map&&@maps[key]==h&&BlueGalarFirstMineNative::MAPS[key]==map.map_id&&
        @attest.call(map,map.map_id,h)==true
    end
    def with_receipt(role,who,**attrs)
      return false if @receipt
      r={owner:who[2],starter:who[3],**attrs}.freeze
      @receipt=[role,who,r].freeze
      begin
        yield(r)==true
      ensure
        @receipt=nil
      end
    end
    def evidence(role,r,who,_pins)
      @receipt&&@receipt[0]==role&&@receipt[1]==who&&@receipt[2].equal?(r)&&owner==who
    end
    def permitted(ticket)
      who=ticket[:owner]
      return false unless who&&owner==who&&@isolated.call==true
      min=STEPS.fetch(ticket[:token])[0]
      dep=rank(who)
      return false unless dep&&dep>=min
      return true if ticket[:token]!=:mine_to_r04
      with_receipt(:first_mine_north,who,target:ticket[:target]){|r|@story.north_allowed?(r)}
    end
    def step_proof(step,ticket,who)
      return false unless who.equal?(ticket[:owner])&&permitted(ticket)
      key=ticket[:token]
      role,eid,cap,point,face,_=BlueGalarFirstMineNative::DOORS.fetch(key)
      if step==:arrival
        return verify_map($game_map,ticket[:role],ticket[:pin])
      end
      return false unless [:arm,:depart].include?(step)&&ticket[:source].equal?($game_map)&&
        verify_map($game_map,role,@maps[role])
      i=ticket[:interpreter]
      e=i.get_self
      e&&e.equal?($game_map.events[eid])&&e.trigger==0&&e.name=="GALAR_G03_"+key.to_s.upcase&&
        [e.x,e.y]==cap&&e.list.equal?(i.instance_variable_get(:@list))&&
        [$game_player.x,$game_player.y,$game_player.direction]==[*point,face]
    end
    def accepted(cue)
      t=cue[:ticket];who=cue[:owner]
      return false unless cue[:scope]==:first_mine&&cue[:cohort]==@revision&&cue[:native_map].equal?($game_map)&&
        cue[:at]==t[:target]&&step_proof(:arrival,t,who)==true
      if t[:token]==:r03_to_mine
        return false unless with_receipt(:first_mine_entry,who,arrival:cue[:at]){|r|@story.record_mine_entry(r)}
      end
      next_rank=STEPS[t[:token]][1]
      who[0].instance_variable_set(STORE,[1,who[2],who[3],next_rank].freeze) if next_rank>rank(who)
      true
    end
    def bede_contact?(live,i,who)
      return false unless owner==who&&verify_map(live,:mine,@maps[:mine])&&$game_player
      at,stand,face=@actors.fetch(:first_mine_bede)
      e=i.get_self
      e&&[e.x,e.y]==at&&[$game_player.x,$game_player.y,$game_player.direction]==[*stand,face]
    end
    def contact(token,who,i)
      dep=rank(who)
      return false unless owner==who&&dep&&dep>=(token==:route3_sonia ? 1 : 2)
      return with_receipt(token,who){|r|@story.sonia(r)} if token==:route3_sonia
      # Only the separately authenticated Bede battle adapter may supply this
      # exact opponent and result; no dialogue wins or reused outsider team.
      battle=@battle.call(BlueGalarFirstMineStory::BEDE,BlueGalarFirstMineStory::TEAM,who,i)
      return false unless battle.is_a?(Hash)&&battle[:player].equal?(who[1])&&battle[:from_native_battle]==true&&
        owner==who&&verify_map($game_map,:mine,@maps[:mine])
      with_receipt(token,who,stock_result:battle[:stock_result],trainer:battle[:trainer],roster:battle[:roster],
        from_native_battle:true){|r|@story.record_bede(r)}
    end
  end
  private_constant :Scope
end
