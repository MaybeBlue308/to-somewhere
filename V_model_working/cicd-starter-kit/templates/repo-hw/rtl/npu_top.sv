// npu_top - top của thiết kế ví dụ: một bộ đếm job.
module npu_top (
  input  logic       clk,
  input  logic       rst_n,
  input  logic       job_done,
  output logic [3:0] jobs
);
  npu_counter #(.W(4)) u_cnt (.clk(clk), .rst_n(rst_n), .en(job_done), .count(jobs));
endmodule
