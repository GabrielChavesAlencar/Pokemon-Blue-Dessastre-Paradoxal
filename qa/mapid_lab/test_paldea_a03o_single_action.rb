require_relative "paldea_a03n_physical_prologue"
require_relative "paldea_a03o_single_action"
controller=PaldeaA03oSingleAction
class ActionPortDouble
  attr_accessor :transaction,:callback,:fail_arm,:world_mutation,:wrong_owner,:invalid_ready
  attr_reader :hot,:calls,:displayed
  def initialize
    @hot=[]
    @calls=[]
    @displayed=0
  end
  def ready?
    @hot.empty? && !@invalid_ready
  end
  def pose
    [8027,22,9,8]
  end
  def snapshot
    [@hot.dup,@world_mutation]
  end
  def owner?(id)
    @hot==[id] && !@wrong_owner
  end
  def arm
    @calls << :arm
    @hot << 451
    raise "fault after arming" if @fail_arm
  end
  def restore
    @calls << :restore
    @hot.delete(451)
  end
  def show
    @displayed+=1
  end
  def run_action
    @calls << :run
    @callback.call
  end
end
factory=lambda do
  draft=controller::INTRO::Order.new
  port=ActionPortDouble.new
  t=controller::Transaction.new(draft,451,port)
  port.transaction=t
  [draft,port,t]
end
order,port,t=factory.call
port.callback=lambda do
  raise "different event was accepted" if t.observe(452,port.pose) { raise "wrong event" }
  raise "wrong pose was accepted" if t.observe(451,[8027,22,9,2]) { raise "wrong pose" }
  raise "expected event did not show" unless t.observe(451,port.pose) { port.show }
  raise "same page replayed" if t.observe(451,port.pose) { raise "duplicate" }
end
raise "normal completion failed" unless t.drive && !t.unsafe? && port.displayed==1 && order.next_id==452 &&
  port.hot.empty? && port.calls==[:arm,:run,:restore] && t.drive==false
raise "page accepted outside frame" if t.observe(451,port.pose) { raise "outside" }

order,port,t=factory.call
port.fail_arm=true
begin
  t.drive
  raise "did not abort"
rescue RuntimeError => e
  raise unless e.message=="fault after arming"
end
raise "partial arm not rolled back" unless port.hot.empty? && order.next_id==451

order,port,t=factory.call
port.callback=lambda { t.observe(451,port.pose) { raise "dialogue interrupted" } }
begin
  t.drive
  raise "did not abort"
rescue RuntimeError => e
  raise unless e.message=="dialogue interrupted"
end
raise "failed dialogue proceeded" unless port.hot.empty? && order.next_id==451 && port.calls==[:arm,:run,:restore]

order,port,t=factory.call
port.wrong_owner=true
port.callback=lambda { t.observe(451,port.pose) { raise "another scene may not show" } }
raise "accepted wrong interpreter owner" unless t.drive==false && order.next_id==451 && port.hot.empty?

order,port,t=factory.call
port.callback=lambda { t.observe(451,port.pose) { port.world_mutation=true } }
raise "changed world was not poisoned" unless t.drive==false && t.unsafe? && order.next_id==451 && port.hot.empty?

order,port,t=factory.call
port.hot<<452
raise "armed a second page while one already active" unless t.drive==false && port.hot==[452] && port.calls.empty?
puts "MAPID_PALDEA_A03O_ONE_ACTION_TRANSACTION_ROLLBACK_OK"
