# Disposable native reunion; event presence is not a distributed story unlock.
module AlolaMeadowNebbyReturnQA
  MARK = "ALOLA_AL01BE_NATIVE_LILLIE_NEBBY_RETURN_OK"
  AT = [6036,1,16].freeze
  CAVE = [6037,25,1].freeze
  FORK = [6012,9,14].freeze
  IDS = [992,993].freeze
  Receipt = Struct.new(:owner,:challenger,:outcome)
  Result = Struct.new(:owner,:challenger,:map,:actors)

  def self.need(ok,why)
    AlolaReconContactQA.need(ok,"Meadow: #{why}")
  end

  def self.observe(witness,actor)
    need(@witness.nil? && @actor.nil?,"nested Meadow Action")
    @witness,@actor = witness,actor
    begin
      yield
    ensure
      @witness=@actor=nil
    end
  end

  def self.heard
    need(@witness && @actor && @actor.id==IDS[0] &&
      pbMapInterpreter.running? && pbMapInterpreter.get_self.equal?(@actor) &&
      $game_map.events[@actor.id].equal?(@actor) && @witness.position==AT &&
      $game_player.direction==2,"foreign or off-tile Meadow Action")
    @witness.meadow_heard
  end

  module Witness
    def run
      @recon_owner=Object.new.freeze
      @recon_tickets={}
      @meadow_results={}
      @meadow_denied=Hash.new(0)
      @meadow_facing=0
      @meadow_return=false
      super
      AlolaMeadowNebbyReturnQA.need(position==FORK && @meadow_results.keys==%w[Dulse Soliera] &&
        @meadow_denied=={early:1,forged:2,repeat:2} && @meadow_facing==2 &&
        @meadow_results.values.all? { |v| v.owner.equal?(@recon_owner) &&
          v.map==6036 && v.actors==%w[Lillie Nebby] },
        "reunion, ownership, counters or physical return not proved")
      File.binwrite("Data/blue-alola-meadow-nebby-pass.txt",
        [ENV.fetch("BLUE_ALOLA_ROUTE03_NONCE"),MARK,@meadow_results.length,
         @meadow_denied.fetch(:early),@meadow_denied.fetch(:forged),@meadow_denied.fetch(:repeat),
         @meadow_facing,*position,0].join(","))
    end

    def recon_heard(id,name)
      before=id==990 ? @recon_outcomes[name]&.dup : nil
      super
      return unless id==990 && before==[2] && @recon_outcomes[name]==[2,1]
      AlolaMeadowNebbyReturnQA.need(position==[6037,11,16] && pbMapInterpreter.running? &&
        pbMapInterpreter.get_self.equal?($game_map.events.fetch(990)) && !@recon_tickets.key?(name),
        "victory did not originate from the owned Seaward challenger")
      @recon_tickets[name]=Receipt.new(@recon_owner,name,1).freeze
    end

    def action(from,to,*args)
      if from==AT && to==CAVE
        AlolaMeadowNebbyReturnQA.need(@recon_tickets.empty? && !@meadow_return,
          "Meadow scene armed before the Seaward visit")
        with_meadow_pair { |actor| meadow_press(actor,"Dulse",nil,:early) }
      end
      super
      return unless from==CAVE && to==AT
      AlolaMeadowNebbyReturnQA.need(position==AT && @recon_tickets.keys==%w[Dulse Soliera] &&
        !@meadow_return,"return lacks the two verified Seaward testimonies")
      @meadow_return=true
      with_meadow_pair do |actor|
        @recon_tickets.each do |name,ticket|
          $game_player.turn_up
          AlolaMeadowNebbyReturnQA.need(!$game_player.check_event_trigger_there([0]),
            "wrong facing started Lillie")
          settle(AT)
          @meadow_facing+=1
          fake=ticket.dup.freeze
          AlolaMeadowNebbyReturnQA.need(fake==ticket && !fake.equal?(ticket),"invalid forged control")
          meadow_press(actor,name,fake,:forged)
          meadow_press(actor,name,ticket,:granted)
          meadow_press(actor,name,ticket,:repeat)
        end
      end
    end

    def meadow_base_events; @native_joined_verdant ? [] : [901,902]; end

    def with_meadow_pair
      owner=$game_map
      ids=owner.events.keys.sort
      actors=[]
      AlolaMeadowNebbyReturnQA.need(position==AT && still? && ids==meadow_base_events,
        "wrong Meadow staging at #{position.inspect}; events=#{ids.inspect}; expected=#{meadow_base_events.inspect}")
      [[1,17,"Lillie"],[2,17,"Nebby"]].zip(IDS).each do |data,id|
        x,y,name=data
        ev=RPG::Event.new(x,y)
        ev.id=id
        ev.name=name
        page=ev.pages.fetch(0)
        page.graphic.character_name="AlolaNeutralReconQA"
        page.trigger=0
        page.through=false
        page.list=[RPG::EventCommand.new(0,0,[])]
        if id==IDS[0]
          page.list.unshift(RPG::EventCommand.new(355,0,["AlolaMeadowNebbyReturnQA.heard"]))
        end
        live=Game_Event.new(6036,ev,owner)
        owner.events[id]=live
        actors << live
      end
      @meadow_pair=actors.freeze
      yield actors.fetch(0)
    ensure
      if actors
        actors.each do |live|
          AlolaMeadowNebbyReturnQA.need(owner.events[live.id].equal?(live),"Meadow actor owner changed")
          owner.events.delete(live.id)
        end
      end
      @meadow_pair=nil
    end

    def meadow_press(actor,name,ticket,expected)
      AlolaMeadowNebbyReturnQA.need(still? && position==AT && @meadow_attempt.nil? &&
        !$game_player.passable?(AT[1],AT[2],2),"contact tile unstable")
      before=recon_progress
      previous=@meadow_results.dup
      @meadow_attempt=[name,ticket]
      @meadow_reply=nil
      $game_player.turn_down
      AlolaMeadowNebbyReturnQA.observe(self,actor) do
        AlolaMeadowNebbyReturnQA.need($game_player.check_event_trigger_there([0]) &&
          actor.starting,"native Meadow Action failed")
        settle(AT)
      end
      AlolaMeadowNebbyReturnQA.need(@meadow_reply==expected && recon_progress==before &&
        (expected==:granted ? @meadow_results.keys==previous.keys+[name] : @meadow_results==previous),
        "changed bag, story, or reply for #{name}/#{expected}")
    ensure
      @meadow_attempt=nil
    end

    def meadow_heard
      AlolaMeadowNebbyReturnQA.need(@meadow_attempt && @meadow_reply.nil? &&
        @meadow_pair.map(&:name)==%w[Lillie Nebby] &&
        @meadow_pair.all? { |e| $game_map.events[e.id].equal?(e) },
        "invalid Meadow witness")
      name,ticket=@meadow_attempt
      owned=@recon_tickets[name]
      @meadow_reply = if !@meadow_return
                        :early
                      elsif !owned || !owned.equal?(ticket) ||
                          !ticket.owner.equal?(@recon_owner) || ticket.outcome!=1
                        :forged
                      elsif @meadow_results.key?(name)
                        :repeat
                      else
                        @meadow_results[name]=Result.new(@recon_owner,name,6036,%w[Lillie Nebby].freeze).freeze
                        :granted
                      end
      @meadow_denied[@meadow_reply]+=1 unless @meadow_reply==:granted
    end
  end
end

AlolaRoute03MeadowNative::Witness.prepend(AlolaMeadowNebbyReturnQA::Witness)
