# frozen_string_literal: true

module BlueAlolaV01CharjabugRoller
  ROTATIONS={
    nw:[0,1,4,3], ne:[1,2,5,4], sw:[3,4,7,6], se:[4,5,8,7]
  }.freeze
  TARGETS=[[3,4,5],[3,4,5],[2,4,6]].freeze
  # The original USUM button sequences produce the target lines. Derive the
  # translated 3×3 starting pictures by inverting those moves, not by adding
  # a hidden unlock shortcut after a fixed number of presses.
  DOCUMENTED=[[:se,:nw],[:se,:sw,:sw],[:sw,:ne,:nw,:nw]].freeze

  module_function
  def rotate(with,corner)
    ring=ROTATIONS.fetch(corner)
    result=with.dup
    ring.each_with_index { |pos,i| result[pos]=with[ring[(i+1)%ring.length]] }
    result.freeze
  end
  def start(level)
    target=TARGETS.fetch(level)
    row=Array.new(9) { |i| target.include?(i) }.freeze
    DOCUMENTED.fetch(level).reverse_each do |p|
      3.times { row=rotate(row,p) }
    end
    row
  end
  def board(level,moves)
    moves.reduce(start(level)) { |s,p| rotate(s,p) }
  end
  def solved?(level,grid)
    grid.each_index.select { |i| grid[i] }==TARGETS.fetch(level)
  end
  def picture(level,grid)
    goal=TARGETS.fetch(level)
    lines=grid.each_slice(3).map { |row| row.map { |v| v ? "[ C ]" : "[ . ]" }.join(" ") }
    targets=Array.new(9) { |i| goal.include?(i) ? "[ + ]" : "[ . ]" }.each_slice(3).map { |row| row.join(" ") }
    lines.zip(targets).map { |a,b| "        #{a}      #{b}" }.join("\n")
  end
end
