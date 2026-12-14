# Battle contact adapter for Kabu's fixed gym mission, not route grass spawns.
# A real runtime battle host must attest the concrete competing trainer,
# wild object and final actor. No solo substitution and no synthetic points.
module BlueGalarKabuMissionHost
  PINS={}.freeze
  BATTLE={
    litwick:[:LITWICK,25,7360,[16,9]].freeze,
    vulpix:[:VULPIX,24,7361,[10,20]].freeze,
    sizzlipede:[:SIZZLIPEDE,25,7362,[22,20]].freeze
  }.freeze
  BOARDS=["c83ffd411f39df3e1dfecad7e6793da666d6dd97",33,28].freeze
  EDGE={entry:[7363,[16,27],[16,26],2].freeze,finish:[7364,[16,0],[16,1],8].freeze}.freeze
  DIR={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.transform_values(&:freeze).freeze

  def self.prepare(revision:,map_id:,map_sha:,contacts:,owner:,qualified:,attest_map:,battle:,attest_battle:,reset_runtime:)
    return nil if @active||!revision.is_a?(String)||!PINS.key?(revision)||
      !map_id.is_a?(Integer)||!map_id.between?(7000,7999)||!hex?(map_sha)||
      !contacts.is_a?(Hash)||contacts.keys.sort!=BATTLE.keys.sort||
      ![owner,qualified,attest_map,battle,attest_battle,reset_runtime].all?{|p|p.is_a?(Proc)}
    rows=contacts.to_h do |key,row|
      sp,lv,id,tile=BATTLE.fetch(key)
      return nil unless row.is_a?(Hash)&&row.keys.sort==[:action,:stand,:face,:id,:species,:level].sort&&
        row.values_at(:id,:action,:species,:level)==[id,tile,sp,lv]&&
        row[:stand].is_a?(Array)&&row[:stand].size==2&&row[:stand].all?{|i|i.is_a?(Integer)&&i>=0}&&
        DIR.key?(row[:face])&&row[:stand].zip(DIR[row[:face]]).map{|x,y|x+y}==tile
      [key,[row[:id],tile.dup.freeze,row[:stand].dup.freeze,row[:face]].freeze]
    end.freeze
    sig=rows.sort.map{|key,row|[key,*row.flatten,*BATTLE[key].first(2)].join(",")}
    return nil unless BlueGalarRailEngineEnvelope.sha256((["galar:kabu:mission:v1",map_id,map_sha]+sig).join("\n"))==PINS[revision]
    Candidate.new(map_id,map_sha.dup.freeze,rows,owner,qualified,attest_map,battle,attest_battle,reset_runtime)
  rescue StandardError
    nil
  end
  def self.publish!(ready)
    return false if @active||!ready.is_a?(Candidate)
    @active=ready
    true
  end
  def self.active;@active;end
  def self.hex?(s);s.is_a?(String)&&s.match?(/\A[a-f0-9]{64}\z/);end
  private_class_method :hex?

  class Candidate
    def initialize(id,sha,seats,owner,gate,map,battle,proof,reset)
      @id,@sha,@seats,@owner,@gate,@map,@battle,@proof,@reset=id,sha,seats,owner,gate,map,battle,proof,reset
    end
    def enter!(i)
      who=identity
      return false unless who&&contact?(:entry,i)&&!@current
      @frame=Object.new
      key=@frame
      auth=->(kind,gym,row){gym==:kabu&&identity==who&&row[:token].equal?(key)&&proof_scope?(kind,row)}
      b=BlueGalarFirstGymMissionContacts.bind(gym: :kabu,board:BOARDS,role:@id,player:who[1],owner:who[2],
        auth:auth,apply:->(_kind,_state,r){@reset.call(r,who)==true})
      return false unless b&&b.begin!(base(who).merge(token:key))
      @current={who:who,contract:b,key:key,wilds:[],cooldown:nil,scored:0,points:0}
      true
    end
    def encounter!(role,i)
      c=@current
      who=identity
      return :closed unless c&&who&&c[:who]==who&&!@busy&&@seats.key?(role)&&
        c[:points]<5&&c[:cooldown]!=role&&contact?(role,i)
      sp,lv,id,_=BATTLE.fetch(role)
      req={scope: :kabu_fire_challenge,map:@id,owner:who[2],starter:who[3],actor:role,
        event:id,species:sp,level:lv,callback_nonce:Object.new,interpreter:i,
        require_competing_trainer:true,retain_actual_capture:true}.freeze
      @busy=true
      begin
        r=@battle.call(req)
        return :closed unless @current.equal?(c)&&same_owner==who
        # A native blackout may already have moved outside the room. Its
        # verified reset observer, not an unauthenticated encounter, clears the attempt.
        return :closed unless identity==who&&contact?(role,i)
        return :retry unless r.is_a?(Hash)&&r[:request].equal?(req)&&r[:native_battle]==true&&
           r.values_at(:map,:owner,:starter,:actor,:species,:level)==req.values_at(:map,:owner,:starter,:actor,:species,:level)&&
           r[:battle_size]==[2,1]&&r[:partner_id].is_a?(Integer)&&r[:partner_id]!=who[2]&&
           defined?(Pokemon)&&r[:wild_object].is_a?(Pokemon)&&r[:wild_object_id]==r[:wild_object].object_id&&
           r[:wild_object].species==sp&&r[:wild_object].level==lv&&
           [:player_caught,:player_knockout,:competing_trainer_knockout,:fled,:blackout].include?(r[:outcome])&&
           @proof.call(req,r,who)==true
        wild=r[:wild_object]
        return :retry if c[:wilds].any?{|seen|seen.equal?(wild)}
        # Retain the object for the duration of this attempt, preventing
        # object_id reuse. A real different encounter releases the last patch.
        c[:wilds]<<wild
        c[:cooldown]=role
        outcome={player_caught: :captured,player_knockout: :player_ko}.fetch(r[:outcome],nil)
        return :retry unless outcome
        payload=base(who).merge(token:c[:key],actor:role,species:sp,native_battle:true,outcome:outcome,
          encounter_seq:c[:scored]+1)
        return :retry unless c[:contract].catch_result(role,payload)
        c[:scored]+=1
        c[:points]+= outcome==:captured ? 2 : 1
        outcome
      ensure
        @busy=false
      end
    end
    def finish!(i)
      c=@current
      who=identity
      return nil unless c&&c[:who]==who&&!@busy&&contact?(:finish,i)
      c[:contract].finish(base(who).merge(token:c[:key]))
    end
    def abandon!(receipt)
      c=@current
      who=same_owner
      return false unless c&&c[:who]==who&&!@busy&&receipt.is_a?(Hash)&&$game_map&&$game_map.map_id!=@id&&
        receipt.values_at(:from_map,:to_map,:native_transfer)==[@id,$game_map.map_id,true]&&
        [:exit,:blackout].include?(receipt[:reason])&&@reset.call(receipt,who)==true&&same_owner==who
      # True restore authority is the caller's signed native exit/blackout
      # witness; abandoning never writes a save or alters the player's party.
      @current=nil
      @frame=nil
      true
    end

    private
    def same_owner
      who=@owner.call
      return nil unless $PokemonGlobal&&$player&&who.is_a?(Array)&&who.size==4&&
        who[0].equal?($PokemonGlobal)&&who[1].equal?($player)&&who[2]==$player.id&&who[3].is_a?(Integer)
      who.dup.freeze
    end
    def identity
      who=same_owner
      return nil unless who&&@gate.call(who)==true&&$game_map&&$game_map.map_id==@id&&@map.call($game_map,@id,@sha)==true
      who
    end
    def base(who);{map:@id,owner:who[2]};end
    def proof_scope?(kind,row)
      case kind
      when :enter,:finish then true
      when :native_capture_outcome then @busy==true&&BATTLE.key?(row[:actor])
      else false
      end
    end
    def contact?(role,i)
      row=@seats[role]||EDGE[role]
      e=i&&i.get_self
      return false unless row&&$game_system&&i&&i.equal?($game_system.map_interpreter)&&i.running?&&
        $game_temp&&!$game_temp.in_battle&&!$game_temp.player_transferring&&$game_player&&e&&
        e.map_id==@id&&e.id==row[0]&&$game_map.events[e.id].equal?(e)&&
        e.name=="GALAR_KABU_MISSION_"+role.to_s.upcase&&e.trigger==0&&
        e.list.equal?(i.instance_variable_get(:@list))&&[e.x,e.y]==row[1]&&
        [$game_player.x,$game_player.y,$game_player.direction]==[*row[2],row[3]]
      true
    end
  end
  private_constant :Candidate
end
