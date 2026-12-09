# Native Kukui Action and walk on the southern half of the existing fork.
module AlolaRoute03KukuiQA
  MARK="ALOLA_AL01BG_NATIVE_KUKUI_SOUTH_LANE_OK"
  AT=[6012,35,1].freeze
  MEADOW=[6036,40,14].freeze
  FORK=[6012,9,14].freeze
  WAYPOINT=[6012,19,22].freeze
  ENDPOINT=[6012,32,14].freeze
  ID=995
  Invite=Struct.new(:owner,:challenger,:goal)

  def self.neighbor_mount_expected?
    defined?(AlolaRoute03KukuiIkiQA).nil? ?
      !File.exist?("Data/Map6010.rxdata") && !File.exist?("Data/Map6000.rxdata") :
      [6010,6000].all? { |id| File.exist?("Data/Map#{id}.rxdata") &&
        load_data("Data/Map#{id}.rxdata").events.empty? }
  end

  def self.need(ok,why)
    AlolaReconContactQA.need(ok,"Kukui: #{why}")
  end

  def self.watch(w,actor)
    need(@w.nil? && @actor.nil?,"nested action")
    @w,@actor=w,actor
    begin
      yield
    ensure
      @w=@actor=nil
    end
  end

  def self.heard
    need(@w && @actor && @w.position==AT && $game_player.direction==6 &&
      pbMapInterpreter.running? && pbMapInterpreter.get_self.equal?(@actor) &&
      $game_map.events[ID].equal?(@actor),"foreign prompt")
    @w.kukui_heard
  end

  module Witness
    def run
      @hau_victories={}
      @kukui_invites={}
      @kukui_denied=Hash.new(0)
      super
      AlolaRoute03KukuiQA.need(position==FORK && @kukui_invites.keys==%w[Dulse Soliera] &&
        @kukui_invites.values.all? { |a| a.owner.equal?(@recon_owner) && a.goal==:iki } &&
        @kukui_denied=={early:1,forged:2,repeat:2},
        "southern walk eligible only after both verified contacts")
      rows=File.readlines("Data/blue-alola-fork-south.csv",chomp:true)
      AlolaRoute03KukuiQA.need(rows.length.between?(35,48),"wrong southern lane")
      saw=false
      rows.each do |row|
        fields=row.split(",").map { |n| Integer(n,10) }
        d,x,y=fields
        dx,dy={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.fetch(d)
        mid,cx,cy=position
        AlolaRoute03KukuiQA.need(fields.length==3 && mid==6012 && [cx+dx,cy+dy]==[x,y],
          "non-local southern movement")
        walk(d,[6012,x,y])
        saw=true if position==WAYPOINT
      end
      AlolaRoute03KukuiQA.need(position==ENDPOINT && saw && AlolaRoute03KukuiQA.neighbor_mount_expected?,"south lane bypass or unexpected route unlock")
      File.binwrite("Data/blue-alola-route03-kukui-pass.txt",
        [ENV.fetch("BLUE_ALOLA_ROUTE03_NONCE"),MARK,@kukui_invites.length,
         @kukui_denied.fetch(:early),@kukui_denied.fetch(:forged),@kukui_denied.fetch(:repeat),
         rows.length,*position,0].join(","))
    end

    def hau_heard
      name=@hau_attempt.first
      previous=@hau_results.key?(name)
      super
      return unless !previous && @hau_reply==:won
      AlolaRoute03KukuiQA.need(pbMapInterpreter.running? && position==AT &&
        pbMapInterpreter.get_self.equal?($game_map.events.fetch(AlolaRoute03HauQA::ID)),
        "unowned native Hau result")
      @hau_victories[name]=@hau_results.fetch(name)
    end

    def action(from,to,*args)
      if from==AT && to==MEADOW
        with_kukui { |actor| kukui_press(actor,"Dulse",nil,:early) }
      end
      super
      return unless from==MEADOW && to==AT
      with_kukui do |actor|
        @hau_victories.each do |name,result|
          kukui_press(actor,name,result.dup.freeze,:forged)
          kukui_press(actor,name,result,:granted)
          kukui_press(actor,name,result,:repeat)
        end
      end
    end

    def with_kukui
      owner=$game_map
      AlolaRoute03KukuiQA.need(position==AT && still? && owner.events.keys==route03_base_events,
        "wrong stage for Kukui")
      ev=RPG::Event.new(36,1)
      ev.id=ID
      ev.name="Kukui"
      page=ev.pages.fetch(0)
      page.graphic.character_name="AlolaNeutralReconQA"
      page.trigger=0
      page.through=false
      page.list=[RPG::EventCommand.new(355,0,["AlolaRoute03KukuiQA.heard"]),
                 RPG::EventCommand.new(0,0,[])]
      actor=Game_Event.new(6012,ev,owner)
      owner.events[ID]=actor
      yield actor
    ensure
      if actor
        AlolaRoute03KukuiQA.need(owner.events[ID].equal?(actor),"Kukui actor replaced")
        owner.events.delete(ID)
      end
    end

    def kukui_press(actor,name,receipt,expected)
      baseline=recon_progress
      AlolaRoute03KukuiQA.need(still? && position==AT && @kukui_attempt.nil? &&
        !$game_player.passable?(AT[1],AT[2],6),"unstable prompt or collision")
      @kukui_attempt=[name,receipt]
      @kukui_reply=nil
      $game_player.turn_right
      AlolaRoute03KukuiQA.watch(self,actor) do
        AlolaRoute03KukuiQA.need($game_player.check_event_trigger_there([0]) &&
          actor.starting,"engine did not start Kukui")
        settle(AT)
      end
      AlolaRoute03KukuiQA.need(@kukui_reply==expected && recon_progress==baseline,
        "unexpected contact result or original game state change")
    ensure
      @kukui_attempt=nil
    end

    def kukui_heard
      AlolaRoute03KukuiQA.need(@kukui_attempt && @kukui_reply.nil?,"wrong prompt state")
      name,receipt=@kukui_attempt
      owner=@hau_victories[name]
      @kukui_reply=if !owner
                     :early
                   elsif !owner.equal?(receipt)
                     :forged
                   elsif @kukui_invites.key?(name)
                     :repeat
                   else
                     @kukui_invites[name]=Invite.new(@recon_owner,name,:iki).freeze
                     :granted
                   end
      @kukui_denied[@kukui_reply]+=1 unless @kukui_reply==:granted
    end
  end
end
AlolaRoute03MeadowNative::Witness.prepend(AlolaRoute03KukuiQA::Witness)
