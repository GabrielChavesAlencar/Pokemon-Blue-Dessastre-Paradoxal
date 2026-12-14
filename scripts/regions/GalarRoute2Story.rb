# Galar Route 2 main-story checkpoint contract. No live maps/events are mounted.
# Original design references: Serebii Pokearth Route 2 and the Galar Route 2
# walkthrough. Visual probes must bind exact native maps/pages separately.
module BlueGalarRoute2Story
  STORE=:@blue_galar_route2_story_v1
  REVISION_PINS={}.freeze
  SCENE={
    leon_tutorial: [7012,"GALAR_R02_LEON_TUTORIAL",0].freeze,
    magnolia_chat: [7025,"GALAR_R02_MAGNOLIA_CHAT",1].freeze,
    hop_outdoors:  [7012,"GALAR_R02_HOP_YARD",2].freeze,
    star:          [7012,"GALAR_R02_WISHING_STAR",3].freeze,
    band:          [7025,"GALAR_R02_MAGNOLIA_BAND",4].freeze,
  }.freeze
  PROTAGONIST=%i[GROOKEY SCORBUNNY SOBBLE].freeze
  HOP={GROOKEY: :SOBBLE,SCORBUNNY: :GROOKEY,SOBBLE: :SCORBUNNY}.freeze
  REWARD=:POKEBALL
  # Story does not use the original checkbox index as a registry ID. A
  # separately attested target digest names the exact maps/pages and slot.
  def self.configure!(revision:,**args)
    raise ArgumentError,"no authenticated Galar Route 2 package" unless REVISION_PINS.key?(revision) && !@contract
    c=Contract.new(**args)
    raise ArgumentError,"wrong reference-bound settings" unless c.digest==REVISION_PINS[revision]
    @contract=c
  end
  def self.active;@contract;end

  class Contract
    def initialize(contacts:,attest_map:,read_opening:,read_tutorial:,read_hop:,read_award:)
      raise ArgumentError,"incomplete route 2 roles" unless contacts.is_a?(Hash) && contacts.keys.sort==SCENE.keys.sort &&
         [attest_map,read_opening,read_tutorial,read_hop,read_award].all?{|k|k.is_a?(Proc)}
      @attest,@opening,@tutorial,@hop,@award=attest_map,read_opening,read_tutorial,read_hop,read_award
      @bindings=contacts.to_h do |k,v|
        raise ArgumentError,"bad route 2 actor proof" unless v.is_a?(Hash) &&
          v.keys.sort==[:id,:xy,:approach,:direction,:sha256].sort &&
          v[:id].is_a?(Integer) && v[:id]>0 && [v[:xy],v[:approach]].all?{|q|q.is_a?(Array)&&q.length==2&&q.all?{|n|n.is_a?(Integer)&&n>=0}} &&
          v[:sha256].is_a?(String)&&v[:sha256].match?(/\A[0-9a-f]{64}\z/)
        off={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}[v[:direction]]
        raise ArgumentError,"bad physical approach" unless off && v[:approach].zip(off).map{|a,b|a+b}==v[:xy]
        [k,{id:v[:id],xy:v[:xy].dup.freeze,approach:v[:approach].dup.freeze,
            direction:v[:direction],sha256:v[:sha256].dup.freeze}.freeze]
      end.freeze
      raise ArgumentError,"actor reused" unless @bindings.map{|k,v|[SCENE[k][0],v[:id]]}.uniq.size==SCENE.size
    end

    def digest
      require "digest"
      rows=@bindings.sort.map {|k,v|[k,SCENE.fetch(k)[0],v[:id],*v[:xy],*v[:approach],v[:direction],v[:sha256]].join(",")}
      Digest::SHA256.hexdigest("galar:route2:story:v1\n"+rows.join("\n"))
    end

    def stage
      record=current
      record && %i[before_tutorial tutorial_finished magnolia_healed endorsed star_granted band_ready][record[:step]]
    end
    def may_leave_yard?
      record=current
      !!(record && (record[:step]<2 || record[:step]>=3))
    end
    def may_board_train?
      record=current
      !!(record && record[:step]==5)
    end

    # Same-owner view of the genuine Magnolia exchange. No save change,
    # battle permission, or item grant follows from reading this receipt.
    def band_receipt(meta)
      return nil unless meta && meta.equal?($PokemonGlobal)
      record=current
      return nil unless record && record[:step]==5
      {schema:1,owner_id:record[:owner],starter_personal_id:record[:starter_id],
       item: :BLUE_GALAR_DYNAMAXBAND,source: :magnolia_exchange}.freeze
    end

    def progress!(key,interpreter)
      old=current
      return :wrong_scene unless old && SCENE.key?(key) && contact?(key,interpreter)
      expected=SCENE.fetch(key)[2]
      return :already_done if old[:step]>expected
      return :too_early if old[:step]<expected
      return :busy if @running
      before=own
      @running=true
      begin
        event=case key
        when :leon_tutorial
          @tutorial.call(before,interpreter)
        when :magnolia_chat,:star,:band
          @award.call(key,before,interpreter)
        when :hop_outdoors
          @hop.call(before,interpreter)
        end
        return :retry unless signed?(key,event,before)
        return :wrong_scene unless same_owner?(before) && current==old && contact?(key,interpreter)
        result=old.merge(step:expected+1)
        result[:hop_decision]=event[:outcome] if key==:hop_outdoors
        $PokemonGlobal.instance_variable_set(STORE,result.freeze)
        :progressed
      ensure
        @running=false
      end
    end

    # 20 optional tutorial balls may be retried independently after either
    # successful tutorial outcome. A full bag never blocks travel or story.
    def claim_leon_balls!(interpreter)
      old=current
      return :wrong_scene unless old && contact?(:leon_tutorial,interpreter)
      return :too_early if old[:step]==0
      return :already_done if old[:leon_balls]
      return :busy if @running
      bag=$bag
      return :retry unless bag
      old_n=bag.quantity(REWARD)
      before=own
      @running=true
      begin
        result=bag.add_all(REWARD,20)
        count=bag.quantity(REWARD)
        return :retry if result==false && count==old_n
        unless result==true && count==old_n+20 && same_owner?(before) && bag.equal?($bag) &&
          current==old && contact?(:leon_tutorial,interpreter)
          diff=count-old_n
          if diff>0
            raise "Galar tutorial reward rollback failed" unless bag.remove_all(REWARD,diff) && bag.quantity(REWARD)==old_n
          end
          raise "Galar tutorial reward received in invalid context"
        end
        $PokemonGlobal.instance_variable_set(STORE,old.merge(leon_balls:true).freeze)
        :granted
      ensure
        @running=false
      end
    end

    private

    def own
      return nil unless $PokemonGlobal && $player
      t=@opening.call($PokemonGlobal)
      return nil unless t.is_a?(Hash)&&t[:owner_id]==$player.id&&t[:starter_personal_id].is_a?(Integer)&&
        PROTAGONIST.include?(t[:starter]) && t[:center_complete]==true
      [$player,$PokemonGlobal,$player.id,t[:starter_personal_id],t[:starter]].freeze
    end
    def same_owner?(captured)
      live=own
      live && live[0].equal?(captured[0]) && live[1].equal?(captured[1]) && live[2,3]==captured[2,3]
    end
    def current
      tuple=own
      return nil unless tuple
      _,meta,id,starter,kind=tuple
      seed={schema:1,owner:id,starter_id:starter,starter:kind,step:0,leon_balls:false,hop_decision:nil}
      return seed unless meta.instance_variable_defined?(STORE)
      r=meta.instance_variable_get(STORE)
      return nil unless r.is_a?(Hash)&&r.keys.sort==seed.keys.sort&&
        r.values_at(:schema,:owner,:starter_id,:starter)==seed.values_at(:schema,:owner,:starter_id,:starter)&&
        r[:step].is_a?(Integer)&&r[:step].between?(0,5)&&[true,false].include?(r[:leon_balls])&&
        (r[:step]<3 ? r[:hop_decision].nil? : [1,2].include?(r[:hop_decision]))
      r
    end
    def contact?(key,i)
      mid,name,_=SCENE.fetch(key)
      b=@bindings.fetch(key)
      return false unless $game_map && $game_map.map_id==mid && $game_player && $game_system &&
        i && i.equal?($game_system.map_interpreter)&&i.running? &&
        [$game_player.x,$game_player.y,$game_player.direction]==b[:approach]+[b[:direction]] &&
        @attest.call($game_map,mid,b[:sha256])==true
      e=$game_map.events[b[:id]]
      e && e.equal?(i.get_self)&&e.map_id==mid&&e.name==name&&e.trigger==0&&
        [e.x,e.y]==b[:xy]&&e.list.equal?(i.instance_variable_get(:@list))
    end
    def signed?(key,event,owner)
      return false unless event.is_a?(Hash)&&event[:owner]==owner[2]&&event[:starter_id]==owner[3]&&event[:action]==key
      case key
      when :leon_tutorial then [:native_tutorial,:already_captured].include?(event[:outcome])
      when :magnolia_chat then event[:outcome]==:native_conversation_healed
      when :hop_outdoors
        # Defeat is a legitimate chapter outcome; an aborted/menu-only battle
        # is not. The actual stock trainer decision and exact team must agree.
        [1,2].include?(event[:outcome]) &&
         event[:team]==[[:WOOLOO,6],[:ROOKIDEE,5],[HOP.fetch(owner[4]),8]] &&
         event[:cash]==(event[:outcome]==1 ? 640 : 0) && event[:endorsement]==:native_given
      when :star then event[:outcome]==:native_star_received
      when :band then event[:outcome]==:native_overnight_band_received
      end
    end
  end
  private_constant :Contract
end
