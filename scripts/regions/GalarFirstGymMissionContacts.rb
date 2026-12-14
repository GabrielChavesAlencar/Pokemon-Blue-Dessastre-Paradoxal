# Physical mission contracts authored from signed Turffield, Hulbury and Motostoke boards.
# Callers supply verified native transfer/collision/battle observers. No installer hooks.
module BlueGalarFirstGymMissionContacts
  BOARDS={
    milo:["d5712b05d854c2ea6febf3d4e68139d0fccebf30",27,43],
    nessa:["2220f4245799db73c45cbe231ec587e275468f9c",34,36],
    kabu:["c83ffd411f39df3e1dfecad7e6793da666d6dd97",33,28]
  }.transform_values(&:freeze).freeze
  GATES=[35,26,17,8].freeze
  BUTTONS={red_1:[:red,20,29],yellow_1:[:yellow,27,25],red_2:[:red,25,22],
           yellow_2:[:yellow,19,21],red_3:[:red,12,22],blue_1:[:blue,11,12],
           blue_2:[:blue,16,11]}.transform_values(&:freeze).freeze
  CATCH={litwick:[:LITWICK,16,9],vulpix:[:VULPIX,10,20],
         sizzlipede:[:SIZZLIPEDE,22,20]}.transform_values(&:freeze).freeze

  def self.bind(gym:,board:,role:,player:,owner:,auth:,apply:)
    return nil unless BOARDS[gym]==board && role.is_a?(Integer) && role>0 &&
      player && owner.is_a?(Integer) && [auth,apply].all?{|fn|fn.is_a?(Proc)}
    Mission.new(gym,role,player,owner,auth,apply)
  end

  class Mission
    def initialize(gym,role,player,owner,auth,apply)
      @gym,@role,@player,@owner,@auth,@apply=gym,role,player,owner,auth,apply
      @start=nil
    end

    def begin!(receipt)
      return false if @start || !valid?(:enter,receipt)
      next_state=case @gym
      when :milo
        ids=receipt[:actor_ids]
        return false unless ids.is_a?(Array)&&ids.length==20&&ids.uniq==ids &&
          ids.all?{|id|id.is_a?(Integer)&&id>0}
        {ids:ids.sort.freeze,passed:[].freeze,stage:0,crossed:[].freeze}.freeze
      when :nessa
        return false unless receipt[:lighthouse]==true && receipt[:circuit_pin].is_a?(String) &&
          receipt[:circuit_pin].match?(/\A[a-f0-9]{64}\z/) && mask?(receipt[:initial_flow])
        {pin:receipt[:circuit_pin].dup.freeze,flow:receipt[:initial_flow].dup.freeze,opened:false}.freeze
      when :kabu
        {scored:[].freeze}.freeze
      end
      @start=next_state
      true
    end

    def wooloo(receipt)
      row=@start
      return false unless @gym==:milo && row && row[:stage]<GATES.length && valid?(:wooloo,receipt)
      n=row[:stage]
      gate=GATES[n]
      id=receipt[:event]
      a,b=receipt.values_at(:before,:after)
      return false unless row[:ids].include?(id) && !row[:crossed].include?(id) &&
        receipt[:gate]==n+1 && xy?(a) && xy?(b) &&
        a[0]==b[0] && b[1]==gate+1 && a[1]==gate+2
      all=row[:crossed]+[id]
      if all.length==20
        want={gate:n+1,ids:all.sort.freeze}.freeze
        return false unless @apply.call(:open_wooloo_gate,want,receipt)==true
        return false unless @start.equal?(row) && valid?(:wooloo,receipt)
        @start=row.merge(stage:n+1,passed:(row[:passed]+[all.sort.freeze]).freeze,crossed:[].freeze).freeze
      else
        @start=row.merge(crossed:all.freeze).freeze
      end
      true
    end

    def valve(button,receipt)
      row=@start
      return false unless @gym==:nessa && row && BUTTONS.key?(button) &&
        valid?(:valve,receipt) && receipt[:button]==button &&
        receipt[:at]==BUTTONS.fetch(button).last(2) &&
        receipt[:pin]==row[:pin] && receipt[:old]==row[:flow] &&
        mask?(receipt[:new]) && receipt[:new].size==row[:flow].size && receipt[:new]!=row[:flow]
      # The adapter validates the exact pinned circuit transition. This
      # registry does not infer plumbing from color or fixed press order.
      return false unless @apply.call(:apply_bound_water_circuit,row,receipt)==true
      return false unless @start.equal?(row) && valid?(:valve_committed,receipt)
      @start=row.merge(flow:receipt[:new].dup.freeze,opened:receipt[:walkable_north]==true).freeze
      true
    end

    def catch_result(actor,receipt)
      row=@start
      return false unless @gym==:kabu && row && CATCH.key?(actor) &&
        valid?(:native_capture_outcome,receipt) && receipt[:actor]==actor &&
        receipt[:species]==CATCH.fetch(actor).first && receipt[:native_battle]==true &&
        [:captured,:player_ko].include?(receipt[:outcome]) &&
        receipt[:encounter_seq]==row[:scored].length+1&&row[:scored].sum{|e|e[2]==:captured ? 2 : 1}<5
      next_rows=row[:scored]+[[actor,receipt[:species],receipt[:outcome],receipt[:encounter_seq]].freeze]
      @start=row.merge(scored:next_rows.freeze).freeze
      true
    end

    def finish(receipt)
      row=@start
      return nil unless row && valid?(:finish,receipt)
      payload=case @gym
      when :milo
        row[:stage]==GATES.length ? {passes:row[:passed]} : nil
      when :nessa
        row[:opened] && receipt[:pin]==row[:pin] && receipt[:native_dry_exit]==true ?
          {lighthouse_contact:true,exact_circuit_solved:true} : nil
      when :kabu
        row[:scored].sum{|entry|entry[2]==:captured ? 2 : 1}>=5 ?
          {captures_and_player_knockouts:row[:scored]} : nil
      end
      payload && payload.merge(complete:true).freeze
    end

    def reset(receipt)
      row=@start
      return false unless row && valid?(:exit_or_blackout,receipt) && @apply.call(:reset_exact_scene,row,receipt)==true
      return false unless @start.equal?(row) && valid?(:exit_or_blackout,receipt)
      @start=nil
      true
    end

    private
    def valid?(kind,receipt)
      receipt.is_a?(Hash) && receipt[:map]==@role && receipt[:owner]==@owner &&
        $player.equal?(@player) && $player.id==@owner && @auth.call(kind,@gym,receipt)==true
    end

    def mask?(v)
      v.is_a?(Array) && !v.empty? && v.length<=64 && v.all?{|b|b==true||b==false}
    end
    def xy?(v)
      _,w,h=BOARDS.fetch(@gym)
      v.is_a?(Array) && v.size==2 && v.all?{|n|n.is_a?(Integer)} &&
        v[0].between?(0,w-1) && v[1].between?(0,h-1)
    end
  end
  private_constant :Mission
end
