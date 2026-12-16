# frozen_string_literal: true
require_relative "campaign"

module Hisui
  # Regional rewards are applied only through a host transaction that atomically
  # updates the real bag/party and the Hisui receipt. A full bag is retryable.
  # No guessed item IDs and no replay of abstract facts or temporary tutorial loans.
  class RewardRuntime
    OWNED_STAMP = /\A(?:mission:\d+(?::(?:\d+:[a-z0-9_-]+|hs01-reward))?|trainer:[a-z0-9_-]+):([a-z0-9_-]+(?::[a-z0-9_-]+)?)\z/
    def initialize(progress:, routes:, resolve_item:, apply_once:)
      @progress, @routes, @resolve_item, @apply_once = progress, routes, resolve_item, apply_once
      @busy = false
    end

    def deliver(labels: nil)
      return {}.freeze if @busy
      report = {}
      @busy = true
      begin
        @progress.grants.to_a.sort.each do |stamp|
          match = OWNED_STAMP.match(stamp)
          next unless match
          label = match[1]
          next if labels && !labels.include?(label)
          route = @routes[label]
          next unless route && route["type"] == "item" && route["temporary"] != true
          native = @resolve_item.call(route.fetch("item"))
          count = route.fetch("count", 1)
          unless native && count.is_a?(Integer) && count.between?(1, 999)
            report[stamp] = :unbound_item
            next
          end
          # Allowed results: :applied, :already_applied, :bag_full. Unknown
          # responses are treated as unconfirmed, not as a successful grant.
          outcome = @apply_once.call(REGION, stamp, native, count)
          report[stamp] = %i[applied already_applied bag_full].include?(outcome) ? outcome : :unconfirmed
        end
      ensure
        @busy = false
      end
      report.freeze
    end
  end
end
